# Employee Polls

A mock web service where a company polls its employees anonymously on important questions.
Admin accounts belong to higher-ups in the company.
Admins create user accounts, and questions.
Users (employees) anonymously answer the questions.

## Installation
### Windows
```
git clone https://github.com/OskariLamsa/CyberSecurityProject
cd CyberSecurityProject/mysite
poetry install --no-root
poetry env activate
```
copy-paste the output of the command and hit enter to enter the environment.

### Linux
```
git clone https://github.com/OskariLamsa/CyberSecurityProject
cd CyberSecurityProject/mysite
poetry install --no-root
eval $(poetry env activate)
```

Then, whether you are using windows or linux, you must create a file called `.env` in the mysite directory.
Run:
```
python3 secret_generator.py
```
This will print 3 secret keys that the application needs. Put them in the .env file, which should look approximately like this:
```
DJANGO_SECRET_KEY='0!)x7*ghkk1*xpt^a@icri!-^$tc^no3h*x&+$&t(-ry+4qhkr'
VOTER_HMAC_KEY='72458183302aec914047fc801b2b2aa7ddfa7eceb2988ef94e13425489cca0f9'
VOTER_ENCRYPTION_KEY='gFy9eBifcpCw6jTiR6lMNDKp9jzebO8qi31xXoVS028='
```
## Usage
The following command sets the project to use the "unsafe" settings. Run it first.
### Security mode setting for windows
```
set DJANGO_SETTINGS_MODULE=mysite.settings_unsafe
```
### Security mode setting for Linux
```
export DJANGO_SETTINGS_MODULE=mysite.settings_unsafe
```
Then run server:
```
python3 manage.py runserver
```
Then navigate to 127.0.0.1:8000/polls.
You can now technically start testing and using the server, but please read below
before you do. It is important!

## Instructions

This project has two settings modes. The unsafe version, which you set in the instructions
above, and a safe version. The reason for this is because the safe and unsafe implementations
differ in their models, which means they differ in databases, and in migrations...

I HIGHLY RECOMMEND that you test all the unsafe features first, then stop the server, make the line-by-line changes
as told in the essay, and finally run on windows:
```
set DJANGO_SETTINGS_MODULE=mysite.settings_safe
```
or on linux:
```
export DJANGO_SETTINGS_MODULE=mysite.settings_safe
```
to switch the app to use the safe database. Then you can test all the vulnerability fixes.
If you instead try to switch between unsafe and safe modes and make all the line-by-line
changes to compare every vulnerability to its fix one-by-one, you will at best tear your hair out from the
amount of work, or at worst, break the app.

`/polls/` is the site for users and `/admin/` takes you to the admin login and dashboard where user account and questions creation is done.
For the purposes of making the testing easier, the users, and admin user have
already been made.
Regular users:
```
alice, bob, charlie
```
Admin:
```
admin
```

All accounts have the same password: `password123`

Note that before a user can vote on questions, they have to change their password.
If you are on unsafe mode, a user must also answer the security question.
The application will remind you of these things on the /polls/ page.

The databases also come with pre-existing questions and votes. You can
look at mysite/polls/management/commands/generate_demo_db.py to see how the
databases are populated if you are interested, but it is not required.

## Help
If you need to for whatever reason restore a database to its original state, you can do the following. 1: Make sure you know which security mode you are using, and that in views.py and in models.py, you have set the fixes to either unsafe or safe mode, as told in the essay. They should correspond your security mode.
/// 2: Run this

```
python manage.py generate_demo_db --security-version unsafe
```
or 
```
python manage.py generate_demo_db --security-version safe
```
Depending on which database you wish to restore.

### If all else fails
You could maybe try installing the project again at a different location
