from flask import render_template, current_app
from flask_babel import _
from app.email import send_email


def send_password_reset_email(user):
    token = user.get_reset_password_token()
    app_name = current_app.config['APP_NAME']
    send_email(_(f'[%(app_name)s] Reset Your Password', app_name=app_name),
               sender=(current_app.config['MAIL_FROM_DISPLAYNAME'], current_app.config['MAIL_FROM']),
               recipients=[user.email],
               text_body=render_template('auth/email/reset_password.txt', user=user, token=token, app_name=app_name),
               html_body=render_template('auth/email/reset_password.html', user=user, token=token, app_name=app_name))