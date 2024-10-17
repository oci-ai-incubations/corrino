import logging
import os

import requests
import argparse
from pathlib import Path
import json
import threading
import queue

"""
    # equivalent cli commands
    #         args: ["oci os object bulk-download --bucket-name Llama-2-7b-chat-hf --dest-dir /oracle/input"]
    #         args: ["oci os object bulk-upload --bucket-name corrino-output-bucket-1 --src-dir /output --no-overwrite"]


https://docs.oracle.com/en-us/iaas/Content/Object/Tasks/usingpreauthenticatedrequests_topic-Working_with_PreAuthenticated_Requests.htm

https://objectstorage.us-ashburn-1.oraclecloud.com/p/CQ6832_p9ucOurrYs_lHtolpQpdnW2CPJzuhnYNgLCc_pRQ4XgtnA82IV8sd7t-e/n/iduyx1qnmway/b/corrino-logs/o/

https://iduyx1qnmway.objectstorage.us-ashburn-1.oci.customer-oci.com/p/CQ6832_p9ucOurrYs_lHtolpQpdnW2CPJzuhnYNgLCc_pRQ4XgtnA82IV8sd7t-e/n/iduyx1qnmway/b/corrino-logs/o/

curl -X GET https://iduyx1qnmway.objectstorage.us-ashburn-1.oci.customer-oci.com/p/CQ6832_p9ucOurrYs_lHtolpQpdnW2CPJzuhnYNgLCc_pRQ4XgtnA82IV8sd7t-e/n/iduyx1qnmway/b/corrino-logs/o/
{"objects":[{"name":"environment.out"},{"name":"process_status.out"}]}#

curl -X GET https://iduyx1qnmway.objectstorage.us-ashburn-1.oci.customer-oci.com/p/CQ6832_p9ucOurrYs_lHtolpQpdnW2CPJzuhnYNgLCc_pRQ4XgtnA82IV8sd7t-e/n/iduyx1qnmway/b/corrino-logs/o/environment.out

"""


def process_upload(par, src_dir):
    raise NotImplementedError(__name__)


def process_download(par_url, dest_dir):
    """
    """

    # be sure there is no '/ at the end
    dest_dir = dest_dir.removesuffix('/')

    print(f'PAR : {par_url}')
    print(f'dest-dir : {dest_dir}')

    path = Path(dest_dir)
    if path.is_dir() is False:
        raise RuntimeError(f'destination directory {dest_dir} does not exist')

    # We are assuming the PAR has the ability to list bucket contents.from

    session = None

    try:
        session = requests.Session()
        adapter = requests.adapters.HTTPAdapter(pool_connections=10, pool_maxsize=200)
        http_headers = {'Content-type': 'application/json'}
        session.mount('https://', adapter)

        json_response = get_object_list(par_url, session=session, http_headers=http_headers)
        payload = json.loads(json_response)
        object_list = payload['objects']
        print(f'object_list : {object_list}')

        if use_queues_and_threads:
            process_object_downloads_concurrently(par_url=par_url,
                                                  object_list=object_list,
                                                  session=session,
                                                  dest_dir=dest_dir)
        else:
            process_object_downloads_serially(par_url=par_url,
                                              object_list=object_list,
                                              session=session,
                                              dest_dir=dest_dir)

    finally:
        session.close()


def get_object_list(url, session, http_headers):

    get_response = session.get(url, headers=http_headers)
    if get_response.status_code not in [200, 202]:
        raise RuntimeError(f'POST Error / {get_response.status_code} / {get_response.text}')

    data = get_response.text
    return data


def process_object_downloads_serially(par_url, object_list, session, dest_dir):

    for object_desc in object_list:
        copy_object_to_dest(url=par_url, object_name=object_desc['name'], session=session, dest_dir=dest_dir)


def copy_object_to_dest(url, session, object_name, dest_dir):
    url = f'{url}{object_name}'
    filepath = f'{dest_dir}/{object_name}'
    print(f'downloading: {filepath}')

    with session.get(url, stream=True) as r:
        r.raise_for_status()
        with open(filepath, 'wb') as f:
            for chunk in r.iter_content(chunk_size=8192):
                # If you have chunk encoded response uncomment if
                # and set chunk_size parameter to None.
                f.write(chunk)


# ----------------------------------------------
# Threaded Queue Processing Helpers
# ----------------------------------------------

use_queues_and_threads = eval(os.getenv('use_queues_and_threads', "True"))
worker_thread_count = int(os.getenv('worker_thread_count', '10'))
processing_queue = queue.Queue()
worker_threads = []


def process_object_downloads_concurrently(par_url, object_list, session, dest_dir):

    for object_desc in object_list:
        put_copy_object_job(url=par_url, object_name=object_desc['name'], session=session, dest_dir=dest_dir)

    start_worker_threads()
    wait_for_threads_to_finish()

def start_worker_threads():

    for x in range(0, worker_thread_count):
        worker_threads.append(threading.Thread(target=process_queued_job,
                                               args=[],
                                               daemon=True))
    for thread in worker_threads:
        thread.start()


def put_copy_object_job(url, session, object_name, dest_dir):
    job = {
        'url': url,
        'session': session,
        'object_name': object_name,
        'dest_dir': dest_dir
    }

    processing_queue.put(job)

def process_queued_job():

    while True:
        try:
            job = processing_queue.get(block=False)
            if job is None:
                print('warning! no job returned from queue')
                continue

            url = job['url']
            session = job['session']
            object_name = job['object_name']
            dest_dir = job['dest_dir']

            copy_object_to_dest(url, session, object_name, dest_dir)

        except queue.Empty:
            print(f'{threading.current_thread().name}: queue processing complete')
            break


def wait_for_threads_to_finish():
    for thread in worker_threads:
        thread.join()


if __name__ == "__main__":

    parser = argparse.ArgumentParser()
    parser.add_argument("-par", "--pre-authenticated-request", required=True)

    upload_group = parser.add_argument_group()
    upload_group.add_argument("-up", "--upload", action="store_true")
    upload_group.add_argument("-src", "--src-dir")

    download_group = parser.add_argument_group()
    download_group.add_argument("-down", "--download", action="store_true")
    download_group.add_argument("-dest", "--dest-dir")
    download_group.add_argument("-include", "--include")
    download_group.add_argument("-exclude", "--exclude")

    parser.add_argument_group(download_group)
    # xor_group = parser.add_mutually_exclusive_group(required=True)
    # xor_group.add_argument_group(upload_group)
    # xor_group.add_argument_group(download_group)

    args = parser.parse_args()

    if args.download is True:
        process_download(args.pre_authenticated_request, args.dest_dir)

    elif args.upload is True:
        process_upload(args.pre_authenticated_request, args.src_dir)

    else:
        print(parser.usage)
