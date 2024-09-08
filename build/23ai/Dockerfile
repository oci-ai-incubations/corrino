FROM oraclelinux:8

RUN dnf install python39 -y
RUN python3 --version

RUN dnf install python39-pip -y
RUN pip3 --version

RUN mkdir /app
WORKDIR /app
ADD . /app/
RUN pip3 install -r requirements.txt

CMD ["python3 --version"]