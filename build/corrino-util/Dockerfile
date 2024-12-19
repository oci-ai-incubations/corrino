FROM oraclelinux:8

RUN dnf install python311 -y
RUN python3 --version

RUN dnf install python3.11-pip -y
RUN pip3 --version

RUN pip install oci-cli
CMD ["oci", "--version"]