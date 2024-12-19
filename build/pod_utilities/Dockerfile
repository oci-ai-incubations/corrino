FROM oraclelinux:8

RUN dnf install python311 -y
RUN python3 --version

RUN dnf install python3.11-pip -y
RUN pip3 --version

RUN mkdir /app
WORKDIR /app

# Note this file expects /pod_utilities files to be co-located in the same folder as this Dockerfile

ADD . /app/

RUN pip3 install -r requirements.txt

# Set environment variables to be utilized or overridden by the program.

ENV par "not-configured"
ENV dest_dir "not-configured"
ENV include ""
ENV exclude ""

ENV use_queues_and_threads="True"
ENV worker_thread_count=10

ENTRYPOINT env; python -m object_storage_utility --dest-dir $dest_dir --pre-authenticated-request $par --download --include $include --exclude $exclude

