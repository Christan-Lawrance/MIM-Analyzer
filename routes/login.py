import logging
from flask import Flask, render_template, request, redirect, url_for, flash, make_response, jsonify, session
from pymongo import MongoClient
from dotenv import load_dotenv
import os
import uuid
import time
from core.auth import validate_session, session_store
from core.database import db_client
from core.sso_auth import entra_auth
 
load_dotenv()
 
logger = logging.getLogger(__name__)
 
# client = MongoClient(os.getenv("MONGO_URI"))
# db = client[os.getenv("MONGO_DB")]
users_collection = db_client.users
regions_accounts_collection = db_client.region_accounts
 
def register_routes(app):
    
    def admin_required(func):
        def wrapper(*args, **kwargs):
            session_data = validate_session(request)
            roles = session_data.get('roles', []) if session_data else []
            if not session_data or 'admin' not in roles:
                flash('Unauthorized action', 'danger')
                return redirect(url_for('login'))
            return func(*args, **kwargs)
        wrapper.__name__ = func.__name__
        return wrapper
 
    @app.route('/', methods=['GET', 'POST'])
    def login():
        try:
            if validate_session(request):
                session_data = validate_session(request)
                roles = session_data.get('roles', [])
                # Restrict upload-only users to upload page
                if set(roles) == {'upload'}:
                    return redirect(url_for('upload_transcript'))
                return redirect(url_for('dashboard'))
           
            if request.method == 'POST':
                user_id = request.form.get('uid')
                password = request.form.get('password')
                requested_admin = request.form.get('role') == 'admin'
 
                logger.info(f"Login attempt for user: {user_id}")
 
                if not user_id or not password:
                    flash('Please fill in all required fields', 'danger')
                    return redirect(url_for('login'))
 
                user = users_collection.find_one({"uid": user_id, "password": password})
 
                if user:
                    roles = user.get('roles')
                    if not roles:
                        # Migrate single role to list
                        roles = [user.get('role', 'user')]
                        users_collection.update_one({"uid": user_id}, {"$set": {"roles": roles}})
                    # If admin checkbox is checked but user is not admin, deny access
                    if requested_admin and 'admin' not in roles:
                        flash('Admin access requires administrator privileges', 'danger')
                        logger.warning(f"Admin access denied for user: {user_id}")
                        # return render_template('login.html'), 403
                        return render_template('loginv2.html'), 403
 
                    session_id = str(uuid.uuid4())
                    session_store[session_id] = {
                        "uid": user_id,
                        "roles": roles,
                        "created_at": time.time(),
                        "requested_admin": requested_admin
                    }
 
                    logger.info(f"User authenticated: {user_id} (role: {roles})")
 
                    # Redirect to privacy notice acknowledgment page instead of directly to dashboard
                    response = make_response(redirect(url_for('privacy_notice')))
                    response.set_cookie('session_id', session_id)
                    return response
                else:
                    flash('Invalid user ID or Password', 'danger')
                    logger.warning(f"Invalid login attempt for user: {user_id}")
           
            return render_template('login.html')
            # return render_template('loginv2.html')
        
        except Exception as e:
            logger.error(f"Login error: {str(e)}", exc_info=True)
            flash('An error occurred during login', 'danger')
            return redirect(url_for('login'))

    @app.route('/sso/login')
    def sso_login():
        """Initiate SSO login flow - redirect to Microsoft login page"""
        try:
            # Generate state for CSRF protection
            state = str(uuid.uuid4())
            
            # Store state in session for validation in callback
            session['sso_state'] = state
            
            # Get authorization URL
            auth_url = entra_auth.get_auth_url(state=state)
            
            logger.info("Redirecting user to Microsoft SSO login")
            return redirect(auth_url)
        except Exception as e:
            logger.error(f"SSO login initiation error: {str(e)}", exc_info=True)
            flash('SSO login is currently unavailable. Please use standard login.', 'danger')
            return redirect(url_for('login'))
    
    @app.route('/sso/callback')
    def sso_callback():
        """Handle SSO callback from Microsoft"""
        try:
            # Validate state parameter for CSRF protection
            state = request.args.get('state')
            stored_state = session.get('sso_state')
            
            if not state or state != stored_state:
                logger.warning("SSO callback state mismatch - possible CSRF attack")
                flash('Authentication failed: Invalid state parameter', 'danger')
                return redirect(url_for('login'))
            
            # Clear the state from session
            session.pop('sso_state', None)
            
            # Check for error from authorization server
            error = request.args.get('error')
            if error:
                error_desc = request.args.get('error_description', 'Unknown error')
                logger.error(f"SSO authorization error: {error} - {error_desc}")
                flash(f'SSO authentication failed: {error_desc}', 'danger')
                return redirect(url_for('login'))
            
            # Get authorization code
            auth_code = request.args.get('code')
            if not auth_code:
                logger.error("No authorization code received in SSO callback")
                flash('Authentication failed: No authorization code', 'danger')
                return redirect(url_for('login'))
            
            # Exchange code for token
            token_result = entra_auth.acquire_token_by_auth_code(auth_code)
            if not token_result:
                flash('Failed to acquire access token', 'danger')
                return redirect(url_for('login'))
            
            # Get user information from Microsoft Graph
            access_token = token_result.get('access_token')
            user_info = entra_auth.get_user_info(access_token)
            
            if not user_info:
                flash('Failed to retrieve user information', 'danger')
                return redirect(url_for('login'))
            
            # Validate user access
            if not entra_auth.validate_user_access(user_info):
                logger.warning(f"Access denied for SSO user: {user_info.get('email')}")
                flash('You do not have access to this application', 'danger')
                return redirect(url_for('login'))
            
            # Determine user role
            roles = entra_auth.determine_user_role(user_info, users_collection)
            
            # Create session
            session_id = str(uuid.uuid4())
            session_store[session_id] = {
                "uid": user_info.get('email'),
                "name": user_info.get('name'),
                "upn": user_info.get('upn'),
                "roles": roles,
                "auth_type": "sso",
                "created_at": time.time(),
                "requested_admin": False
            }
            
            logger.info(f"SSO user authenticated: {user_info.get('email')} (roles: {roles})")
            
            # Redirect to privacy notice
            response = make_response(redirect(url_for('privacy_notice')))
            response.set_cookie('session_id', session_id)
            return response
            
        except Exception as e:
            logger.error(f"SSO callback error: {str(e)}", exc_info=True)
            flash('An error occurred during SSO authentication', 'danger')
            return redirect(url_for('login'))

 
    @app.route('/logout')
    def logout():
        try:
            session_id = request.cookies.get('session_id')
            if session_id in session_store:
                del session_store[session_id]
                logger.info(f"User logged out: {session_id}")
            response = make_response(redirect(url_for('login')))
            response.delete_cookie('session_id')
            return response
        except Exception as e:
            logger.error(f"Logout error: {str(e)}", exc_info=True)
            return redirect(url_for('login'))

    @app.route('/privacy-notice')
    def privacy_notice():
        """Display privacy notice modal and handle acknowledgment"""
        try:
            session_data = validate_session(request)
            if not session_data:
                flash('Session expired. Please login again.', 'danger')
                return redirect(url_for('login'))
            
            # Get user info from session
            uid = session_data.get('uid')
            roles = session_data.get('roles', [])
            requested_admin = session_data.get('requested_admin', False)
            
            # Determine redirect destination based on admin checkbox and role
            if requested_admin and 'admin' in roles:
                next_page = url_for('admin')
            elif set(roles) == {'upload'}:
                next_page = url_for('upload_transcript')
            else:
                next_page = url_for('dashboard')
            
            logger.info(f"Privacy notice shown for user: {uid}")
            return render_template('privacy_notice.html', next_page=next_page)
        except Exception as e:
            logger.error(f"Privacy notice error: {str(e)}", exc_info=True)
            return redirect(url_for('login'))

    @app.route('/acknowledge-privacy', methods=['POST'])
    def acknowledge_privacy():
        """Handle privacy notice acknowledgment"""
        try:
            session_data = validate_session(request)
            if not session_data:
                return jsonify({"success": False, "error": "Session expired"}), 401
            
            uid = session_data.get('uid')
            next_page = request.json.get('next_page', url_for('dashboard'))
            
            # Store privacy acknowledgment in session
            session_store[request.cookies.get('session_id')]['privacy_acknowledged'] = True
            session_store[request.cookies.get('session_id')]['acknowledged_at'] = time.time()
            
            logger.info(f"Privacy notice acknowledged by user: {uid}")
            return jsonify({"success": True, "redirect": next_page})
        except Exception as e:
            logger.error(f"Privacy acknowledgment error: {str(e)}", exc_info=True)
            return jsonify({"success": False, "error": str(e)}), 500
 
    @app.route('/admin')
    def admin():
        try:
            session_data = validate_session(request)
            roles = session_data.get('roles', []) if session_data else []
            if not session_data or 'admin' not in roles:
                flash('Unauthorized access', 'danger')
                return redirect(url_for('login'))
           
            logger.info(f"Admin access by: {session_data.get('uid')}")
            users = list(users_collection.find({}, {'_id': 0}))
            regions_accounts = list(regions_accounts_collection.find({}, {'_id': 0}))
            return render_template('admin.html', users=users, region_accounts=regions_accounts)
        except Exception as e:
            logger.error(f"Admin portal error: {str(e)}", exc_info=True)
            return redirect(url_for('login'))
 
    @app.route('/add_user', methods=['POST'])
    @admin_required
    def add_user():
        try:
            # Accept multiple roles as comma-separated string
            roles_raw = request.form.get('roles') or request.form.get('role')
            if roles_raw:
                roles = [r.strip() for r in roles_raw.split(',') if r.strip()]
            else:
                roles = ['user']
            new_user = {
                "uid": request.form.get('uid'),
                "password": request.form.get('password'),
                "roles": roles
            }
           
            if users_collection.find_one({"uid": new_user['uid']}):
                flash('User ID already exists', 'danger')
                logger.warning(f"Duplicate user creation attempt: {new_user['uid']}")
            else:
                users_collection.insert_one(new_user)
                flash('User created successfully', 'success')
                logger.info(f"New user created: {new_user['uid']}")
        except Exception as e:
            logger.error(f"User creation error: {str(e)}", exc_info=True)
            flash(f'Error creating user: {str(e)}', 'danger')
        return redirect(url_for('admin'))
 
   
    @app.route('/edit_user', methods=['POST'])
    @admin_required
    def edit_user():
        try:
            uid = request.form.get('uid')
            new_password = request.form.get('password')
            roles_raw = request.form.get('roles') or request.form.get('role')
           
            if roles_raw:
                roles = [r.strip() for r in roles_raw.split(',') if r.strip()]
            else:
                roles = ['user']
           
            # Create update data with roles
            update_data = {"roles": roles}
           
            # Only add password to update if it's not empty
            if new_password and new_password.strip():
                update_data["password"] = new_password
           
            users_collection.update_one(
                {"uid": uid},
                {"$set": update_data}
            )
            flash('User updated successfully', 'success')
            logger.info(f"User updated: {uid}")
        except Exception as e:
            logger.error(f"User update error: {str(e)}", exc_info=True)
            flash(f'Error updating user: {str(e)}', 'danger')
        return redirect(url_for('admin'))
 
   
    @app.route('/delete_user', methods=['POST'])
    @admin_required
    def delete_user():
        try:
            uid = request.form.get('uid')
            users_collection.delete_one({"uid": uid})
            flash('User deleted successfully', 'success')
            logger.info(f"User deleted: {uid}")
        except Exception as e:
            logger.error(f"User deletion error: {str(e)}", exc_info=True)
            flash(f'Error deleting user: {str(e)}', 'danger')
        return redirect(url_for('admin'))
 
# register_routes(app)
 
# if __name__ == '__main__':
#     app.run(debug=True)
 
 