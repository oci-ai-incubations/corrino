FROM nginx:latest
COPY ../staticfiles /www/data/static
COPY nginx.conf /etc/nginx/nginx.conf