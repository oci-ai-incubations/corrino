import logging
import os

# import requests
import argparse
from pathlib import Path
import json
import threading
import queue
import sys
import time


"""
    OCI Pre-Authenticated Requests
    
    https://docs.oracle.com/en-us/iaas/Content/Object/Tasks/usingpreauthenticatedrequests_topic-Working_with_PreAuthenticated_Requests.htm

    With a given PAR URL:
    
    https://iduyx1qnmway.objectstorage.us-ashburn-1.oci.customer-oci.com/p/CQ6832_p9ucOurrYs_lHtolpQpdnW2CPJzuhnYNgLCc_pRQ4XgtnA82IV8sd7t-e/n/iduyx1qnmway/b/corrino-logs/o/

    Example fetch object name list: 
        
    curl -X GET https://iduyx1qnmway.objectstorage.us-ashburn-1.oci.customer-oci.com/p/CQ6832_p9ucOurrYs_lHtolpQpdnW2CPJzuhnYNgLCc_pRQ4XgtnA82IV8sd7t-e/n/iduyx1qnmway/b/corrino-logs/o/
    {"objects":[{"name":"environment.out"},{"name":"process_status.out"}]}#

    Example fetch object:
    
    curl -X GET https://iduyx1qnmway.objectstorage.us-ashburn-1.oci.customer-oci.com/p/CQ6832_p9ucOurrYs_lHtolpQpdnW2CPJzuhnYNgLCc_pRQ4XgtnA82IV8sd7t-e/n/iduyx1qnmway/b/corrino-logs/o/environment.out

"""

# ----------------------------------------------
# Download Processing Helpers
# ----------------------------------------------


def process_download(par_url, dest_dir):
    """
    """

    # be sure there is no '/ at the end
    dest_dir = dest_dir.removesuffix('/')

    print(f'PAR : {par_url}')
    print(f'dest-dir : {dest_dir}')

    # path = Path(dest_dir)
    # if path.is_dir() is False:
    #     raise RuntimeError(f'destination directory {dest_dir} does not exist')

    # We are assuming the PAR has the ability to list bucket contents.from

    session = None

    try:
        # session = requests.Session()
        # adapter = requests.adapters.HTTPAdapter(pool_connections=10, pool_maxsize=connection_pool_max)
        http_headers = {'Content-type': 'application/json'}
        # session.mount('https://', adapter)

        # json_response = get_object_list(par_url, session=session, http_headers=http_headers)
        json_response = ''
        payload = json.loads(json_response)
        object_list = payload['objects']
        # print(f'object_list : {object_list}')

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


# ----------------------------------------------
# Serial (Non-Threaded) Helpers
# ----------------------------------------------

def process_object_downloads_serially(par_url, object_list, session, dest_dir):

    print(f'{__name__} / serial mode')

    for object_desc in object_list:
        object_name = object_desc['name']
        copy_object_to_dest(url=par_url, composite_object_name=object_name, session=session, dest_dir=dest_dir)


# ----------------------------------------------
# Threaded Queue Processing Helpers
# ----------------------------------------------

use_queues_and_threads = eval(os.getenv('use_queues_and_threads', 'True'))
connection_pool_max = int(os.getenv('connection_pool_max', '200'))
worker_thread_count = int(os.getenv('worker_thread_count', '100'))
worker_chunk_size = int(os.getenv('worker_chunk_size', 1024*1024*2))
worker_chunk_progress_modulo = int(os.getenv('worker_chunk_progress_modulo', '1000'))
processing_queue = queue.Queue()
worker_threads = []

def process_object_downloads_concurrently(par_url, object_list, session, dest_dir):

    print(f'concurrent mode')
    print(f'worker thread count: {worker_thread_count}')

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
            # print(f'{threading.current_thread().name}: queue processing complete')
            break


def wait_for_threads_to_finish():

    for thread in worker_threads:
        thread.join()

    print(f'queue processing complete')


# ----------------------------------------------
# HTTP Session Helpers
# ----------------------------------------------


def get_object_list(url, session, http_headers):

    get_response = session.get(url, headers=http_headers)
    if get_response.status_code not in [200, 202]:
        raise RuntimeError(f'POST Error / {get_response.status_code} / {get_response.text}')

    data = get_response.text
    return data


def copy_object_to_dest(url, session, composite_object_name, dest_dir):

    if is_object_in_scope(composite_object_name) is False:
        return

    relative_path, filename = split_object_name(composite_object_name)

    dest_path = f'{dest_dir}/{relative_path}'
    Path(dest_path).mkdir(parents=True, exist_ok=True)
    dest_filepath = f'{dest_path}/{filename}'
    if Path(dest_filepath).is_dir():
        print(f'directory :{dest_filepath}')
        return

    url = f'{url}{composite_object_name}'

    # print(f'composite object name: {composite_object_name}')
    # print(f'relative path: {relative_path}')
    # print(f'filename: {filename}')
    # print(f'dest_path: {dest_path}')
    # print(f'------------------------------------------------')
    # print(f'url: {url}')

    print(f'downloading / {composite_object_name}')

    approx_size = 0
    chunk_count = 0
    start = time.perf_counter()
    mb_estimate = 0

    with session.get(url, stream=True) as r:
        r.raise_for_status()
        with open(dest_filepath, 'wb') as f:
            for chunk in r.iter_content(chunk_size=worker_chunk_size):
                f.write(chunk)
                chunk_count += 1
                approx_size += len(chunk)
                mb_estimate = approx_size / 1000000

                if chunk_count % worker_chunk_progress_modulo == 0:
                    print(f'downloading / {composite_object_name} : {mb_estimate:.2f} MB')

    if mb_estimate > 10:
        end = time.perf_counter()
        elapsed = end - start
        ratio = mb_estimate / elapsed
        print (f'completed  / {composite_object_name} : {mb_estimate:.2f} MB / {elapsed:.2f} sec : {ratio:.2f} MB/sec')


# ----------------------------------------------
# Object Name Helpers
# ----------------------------------------------

def split_object_name(object_name):
    parts = object_name.split('/')
    relative_path = '/'.join(parts[:-1])
    filename = parts[-1]
    return relative_path, filename


def is_object_in_scope(object_name):

    global args

    include_match = False
    exclude_match = False

    if args.include:
        for include in args.include:
            if include in object_name:
                include_match = True

    if args.exclude:
        for exclude in args.exclude:
            if exclude in object_name:
                exclude_match = True

    if args.include and include_match is False:
        print(f'include filter / skipping download / {object_name}')
        return False

    if args.exclude and exclude_match is True:
        print(f'exclude filter / skipping download / {object_name}')
        return False

    return True


# ----------------------------------------------
# Upload Processing Helpers
# ----------------------------------------------

def process_upload(par, src_dir):
    raise NotImplementedError(__name__)


# ----------------------------------------------
# Main Entry Point
# ----------------------------------------------

args = None

if __name__ == "__main__":

    for item in sys.argv:
        print(item)

    parser = argparse.ArgumentParser()
    parser.add_argument("-par", "--pre-authenticated-request", required=True)

    # upload_group = parser.add_argument_group()
    # upload_group.add_argument("-up", "--upload", action="store_true")
    # upload_group.add_argument("-src", "--src-dir")

    download_group = parser.add_argument_group()
    download_group.add_argument("-down", "--download", action="store_true")
    download_group.add_argument("-dest", "--dest-dir", required=True)
    download_group.add_argument("-include", "--include", action='append', required=False)
    download_group.add_argument("-exclude", "--exclude", action='append', required=False)

    parser.add_argument_group(download_group)
    # xor_group = parser.add_mutually_exclusive_group(required=True)
    # xor_group.add_argument_group(upload_group)
    # xor_group.add_argument_group(download_group)

    args = parser.parse_args()

    if args.download is True:
        process_download(args.pre_authenticated_request, args.dest_dir)

    # elif args.upload is True:
    #     process_upload(args.pre_authenticated_request, args.src_dir)

    else:
        print(parser.usage)
