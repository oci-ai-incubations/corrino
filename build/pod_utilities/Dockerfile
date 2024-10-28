FROM python:3.9


RUN mkdir /app
WORKDIR /app
ADD ../../pod_utilities /app/
RUN pip3 install -r requirements.txt
#RUN pip3 install oci-cli

CMD ["/bin/sh", "-c"]