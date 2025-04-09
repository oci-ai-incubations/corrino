FROM python:3.9-alpine

RUN mkdir /app
WORKDIR /app
ADD .. /app/
RUN pip3 install -r requirements.txt

RUN python manage.py collectstatic --noinput

EXPOSE 5000
RUN chmod +x gunicorn.sh
ENTRYPOINT ["./gunicorn.sh"]
#ENTRYPOINT ["python manage.py runserver 0.0.0.0:5000"]