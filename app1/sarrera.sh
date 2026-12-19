#!/bin/sh
# app1-en abiarazte-scripta: migrazioak eta Apache
set -e

python manage.py migrate --noinput

exec apache2ctl -D FOREGROUND
