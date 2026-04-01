Last modified: 23/06/2025


Christan Lawrance: 
-----------------------------------------
17/06/2025
Fixed the issue of empty chunking while cleaning the transcripts
Added MIM Scoring 

18/06/2025
Code + prompt enginnering done for finding Active and Passive participants

19/06/2025
Prompts refined and resolved the bug of having particpants name as Unknown Participant.

21/06/2025
Added 'Recalculate' option for already processed transcripts.

23/06/2025
Deploying the Updated code in the VM

24/06/2025
Added 'upload' user allowed only to '/upload' page

25/06/2025
Removed the Recalculate option for already processed transcripts.

27/06/2025
Instead of having ['upload' user allowed only to '/upload' page], 
as suggested by Badri, Role-Based User Access is implemented with 4 Roles: Admin, User, Upload, Delete.

01/07/2025
Integrated the features added by Manoj and Vishnupriya to the final code. Those Features are:
1) Filter by account
2) Sorting by Date and MIM Score
3) Download Excel option 
4) Implemented standardized regions and accounts with a dropdown selection on the upload page. Additionally, provided functionality in the Admin Console to add or remove standardized regions and accounts

05/07/2025
Coding part 100% completed with all new features added and code integration

07/07/2025
Finalized code for MIM Call Analyzer AI Assistant is deployed in Azure Production Environment

13/08/2025
With the help of SAkuntala resolved the issue of Proxy error raised due to processing larger file
Removed the pop-up window for adding suffix for follow - up MI



######################################################################################################################################

Vishnu: 
--------------------------------------------
Below are the modifications:
1. Added deletion functionality in the tabular column. 
2. Added Home button in all the pages.
3. Commented the old_record function(processing.py). 
4. Commented removing the input file(processing.py).
--------------------------------------------

Some changes done in test machine.
1. Not removing the file
2. Not removing duplicate meeting transcripts.
Instead of folder path, picking only the folder name and creating it under the main folder
Imoroved the condition by adding date, region, account as filters to check the existing document
Added Condition to check the whether the incident is already processed or not in the mongodb
Fixed the issues related to mim search.
Code review - in progress


23/06/2025
Added filter by accounts option in the dashboard

26/06/2025
Added sort option for Date and MIM Score

27/06/2025
Added Download Excel option in the dashboard

30/06/2025
Did additional UI changes as requested by Christan

05/07/2025
Modified admin console as per Role Based user Access change done by Christan



Manoj:
-----------------------------------------
Actively reviewing all code changes and modifications to identify potential bugs and optimization opportunities for improved output.

27/06/2025
Implemented standardized regions and accounts with a dropdown selection on the upload page. 
Additionally, provided functionality in the Admin Console to add or remove standardized regions and accounts




Badri:
-----------------------------------------
15/05/2025
#Modified cleaning process. Added refined prompt and chunk size changed to 1024.


