# Employee Polls

A small Django app where staff (admin) users create time-limited, multiple-choice
questions and authenticated employees vote once per question.

## Installation
### Windows
```
git clone https://github.com/OskariLamsa/CyberSecurityProject
cd CyberSecurityProject
poetry install --no-root
poetry env activate
```
paste the output of the command to enter the environment. After that,
```
set DJANGO_SETTINGS_MODULE=mysite.settings_unsafe
```
Then navigate to 127.0.0.1:8000/polls

`/polls/` is for users and `/admin/` is for user account and questions creation.
For the purposes of making the testing easier, the users, and admin user have
already been made. They are as follows:
Regular users:
```
alice, bob, charlie
```
Admin:
```
admin
```

All accounts have the same password: `password123`

The databases also come with pre-existing questions and votes. You can
look at mysite/polls/management/commands/generate_demo_db.py to see how the
databases are populated, but it is not required.
