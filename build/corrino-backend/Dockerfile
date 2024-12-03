FROM oraclelinux:8

RUN dnf install python311 -y
RUN python3 --version

RUN dnf install python3.11-pip -y
RUN pip3 --version

RUN mkdir /app
WORKDIR /app

# this assumes that Dockerfile is positioned in directory containing source / requirements.txt

ADD . /app/
RUN pip3 install -r requirements.txt

RUN python3 manage.py collectstatic --noinput

EXPOSE 5000
RUN chmod +x gunicorn.sh
ENTRYPOINT ["./gunicorn.sh"]
#ENTRYPOINT ["python3 manage.py runserver 0.0.0.0:5000"]