
FROM oraclelinux:8

# uncomment if need arises to clone a repo
#RUN dnf install git -y
#RUN git --version

RUN dnf install python39 -y
RUN python3 --version

RUN dnf install python39-pip -y
RUN pip3 --version

RUN pip3 install oci-cli
RUN oci --version

RUN mkdir /app
WORKDIR /app
ADD .. /app/
RUN pip3 install -r requirements.txt


EXPOSE 5000
#CMD ["python3", "corrino.py"]
#CMD ["flask", "run", "--host=0.0.0.0"]
RUN chmod +x gunicorn.sh
ENTRYPOINT ["./gunicorn.sh"]