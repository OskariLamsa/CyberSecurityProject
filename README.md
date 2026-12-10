# Employee Polls

A small Django app where staff (admin) users create time-limited, multiple-choice
questions and authenticated employees vote once per question.

## Run locally

(These steps are still unfinished)

### Windows
```
git clone https://github.com/OskariLamsa/CyberSecurityProject
python .\mysite\manage.py migrate
python .\mysite\manage.py createsuperuser
python .\mysite\manage.py runserver
```
Then navigate to 127.0.0.1:8000

Open `/polls/` to answer questions and `/admin/` to create questions and employee
accounts. Add at least two choices when creating each question. Only staff users
with the relevant Django admin permissions can create questions; voting requires
an employee account.
