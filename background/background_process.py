
import threading
from time import sleep
import subprocess
import logging

logger = logging.getLogger("app")
sleep_cycle_in_seconds = 2

process = None
passes = 0

def do_background_tasks_loop(self, terminate_after_n_passes=3):
    """
    """

    self.passes = terminate_after_n_passes

    while self.passes:

        logger.debug(f"{self.__class__.__name__} pass {self.passes}")

        self.passes -= 1
        self._do_background_tasks()

        logger.debug(f"{self.__class__.__name__} sleeping ...")
        sleep(sleep_cycle_in_seconds)

    logger.debug(f"{self.__class__.__name__} terminating ...")
    self.process.terminate()


def _do_background_tasks(self):
    """
    """

    program = ['python', 'manage.py', 'process_tasks']
    self.process = subprocess.Popen(program, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    stdout, stderr = self.process.communicate()

    if stdout:
        logger.info(f"{self.__class__.__name__}stdout: {stdout}")

    if stderr:
        logger.info(f"{self.__class__.__name__}stderr: {stderr}")



