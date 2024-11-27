FROM oraclelinux:8

RUN dnf install python311 -y
RUN python3 --version

RUN dnf install python3.11-pip -y
RUN pip3 --version

RUN mkdir /app
WORKDIR /app
ADD pod_utilities /app/

RUN pip3 install -r requirements.txt
#RUN pip3 install oci-cli

CMD ["/bin/sh", "-c"]