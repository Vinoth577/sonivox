TASK: Project-Init

Goals:
- create the project repo using git
- username : vinoth577
- mail: vinothkvinoth036@gmail.com
- init the commits with message and push the code using gh.
- hardening the task-manager create the skills for tasks: TODO/DONE/BLOCKED/etc

PROJECT:
    this project goal is to create the core egine to access/control the other applications especialy the docs(msword, other office apps, libre office etc... ), simply all docs related apps.
this project uses the plugins/extension based arcetecture.
for example:
    the core egine monitor the user voice and pass the commands to the plugins, that plugins translate to the app its connected. 
therefore once core engine api is perfect then we can start build the plugins, so we first focuse on the core.
we going to use the uv as python manager. this project focus on python lang

PROBLEM:
cant find the good models for detect the human voice. or we have to train especialy for the specif wake to optimze the speed of detection and excution
There is no training data available, and the system must work offline.
for example train the model only with words=> zoom, go-next, go-prev, go page no <numbers>
and also have to detect the familiarity example go-next and next-page are same command, but for now we focus initial devp. 


first create the AGENT.md for this project.
create the very stuctured code. dont dumb all codes into single file.
and remove the genral src/ folder, and create the project specif name(root dir name), 

PLUGIN ARCHITECTURE:
All application plugins will live in /home/vinoth/Projects/sonivox-plugins, outside this core repository.
The core owns a shared, versioned plugin API used by every plugin. It must discover plugin manifests and expose metadata, versions, API compatibility, and update availability. Plugin update checks must support local/offline metadata; plugin installation and replacement should remain a separate lifecycle operation.

before start if u have any doubt ask me to calrify the project scope. 


