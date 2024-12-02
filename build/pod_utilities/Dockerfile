FROM python:3.9

RUN mkdir /app
WORKDIR /app

# this assumes that /pod_utilities contents are copied to this directory prior / See corrino-build-pipeline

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
