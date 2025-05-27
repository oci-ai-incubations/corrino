FROM oraclelinux:8

RUN dnf install python311 -y
RUN python3 --version

RUN dnf install python3.11-pip -y
RUN pip3 --version

RUN mkdir /app
WORKDIR /app

# Note this file expects /pod_utilities files to be co-located in the same folder as this Dockerfile

ADD . /app/

# Install pod utilities requirements as well as the OCI CLI.

RUN pip3 install -r requirements.txt
RUN pip3 install oci-cli==3.57.0

CMD ["oci", "--version"]

