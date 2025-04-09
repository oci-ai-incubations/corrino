
FROM oraclelinux:8

# uncomment if need arises to clone a repo
#RUN dnf install git -y
#RUN git --version

#RUN dnf install python39 -y
#RUN python3 --version

#RUN dnf install python39-pip -y
#RUN pip3 --version

#RUN pip3 install oci-cli
#RUN oci --version

RUN curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
RUN install -o root -g root -m 0755 kubectl /usr/local/bin/kubectl
