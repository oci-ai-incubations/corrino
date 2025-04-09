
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
