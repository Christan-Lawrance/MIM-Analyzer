import time

session_store = {}

def validate_session(request):
    session_id = request.cookies.get('session_id')
    if not session_id:
        return None
    
    session_data = session_store.get(session_id)
    if not session_data:
        return None
    
    if time.time() - session_data['created_at'] > 3600:  # Sessions expire after 3600 minutes
        del session_store[session_id]
        return None
    
    return session_data


def has_role(session_data, role):
    """Check if the user has a specific role."""
    return session_data and 'roles' in session_data and role in session_data['roles']
