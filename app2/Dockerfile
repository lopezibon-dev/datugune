# app2: React + Vite. 1) Node-rekin konpilatu; 2) Apache-rekin zerbitzatu
FROM node:24-alpine AS eraikitzea
WORKDIR /app
COPY package.json package-lock.json ./
# Paketeen instalazio-scriptik exekutatu gabe
RUN npm ci --ignore-scripts
# Behar diren fitxategiak bakarrik (ez "COPY . .")
COPY index.html vite.config.js ./
COPY src/ src/
RUN npm run build

FROM httpd:2.4
# mod_proxy eta mod_proxy_http gaitu, 8080 portua (root gabe) eta gure konfigurazioa
COPY apache/app2.conf conf/extra/app2.conf
RUN sed -i \
      -e 's/^#\(LoadModule proxy_module\)/\1/' \
      -e 's/^#\(LoadModule proxy_http_module\)/\1/' \
      -e 's/^Listen 80$/Listen 8080/' \
      conf/httpd.conf \
    && echo "Include conf/extra/app2.conf" >> conf/httpd.conf \
    && chown -R www-data:www-data logs
COPY --from=eraikitzea /app/dist/ htdocs/
USER www-data
EXPOSE 8080
