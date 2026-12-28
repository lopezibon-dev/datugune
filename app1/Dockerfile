# app1: Django, Apache + mod_wsgi-rekin zerbitzatuta
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Apache, mod_wsgi konpilatzeko tresnak eta MySQL bezeroaren liburutegia
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       apache2 apache2-dev build-essential pkg-config default-libmysqlclient-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
# Pakete konpilatuak bakarrik (instalazio-scriptik gabe); mod_wsgi eta mysqlclient iturburutik konpilatu behar dira
RUN pip install --no-cache-dir --only-binary :all: --no-binary mod_wsgi,mysqlclient -r requirements.txt \
    && mod_wsgi-express module-config > /etc/apache2/mods-available/wsgi.load \
    && a2enmod wsgi

# Apache root gabe: 8080 portua (80 root-entzat bakarrik) eta www-data-ren karpetak
COPY apache/app1.conf /etc/apache2/sites-available/app1.conf
RUN a2dissite 000-default && a2ensite app1 \
    && sed -i 's/^Listen 80$/Listen 8080/' /etc/apache2/ports.conf \
    && mkdir -p /var/run/apache2 /var/lock/apache2 \
    && chown -R www-data:www-data /var/run/apache2 /var/lock/apache2 /var/log/apache2

# Kodea fitxategiz fitxategi kopiatzen da (ez "COPY . .": sekreturik ez irudian)
COPY manage.py sarrera.sh ./
COPY konfigurazioa/ konfigurazioa/
COPY datuak/ datuak/

# Fitxategi estatikoak eraikitzean bildu (gako hau ez da exekuzioan erabiltzen)
RUN chmod +x sarrera.sh \
    && DJANGO_SECRET_KEY=eraikitzea python manage.py collectstatic --noinput

USER www-data
EXPOSE 8080
CMD ["./sarrera.sh"]
