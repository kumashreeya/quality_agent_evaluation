"""Queue processor with pickle and dead code."""
import pickle
import json
import os
import sys


UNUSED_MAX_SIZE = 1000
UNUSED_TIMEOUT = 30


def enqueue(item, queue=[]):
    queue.append(item)
    return queue


def dequeue(queue=[]):
    if queue:
        return queue.pop(0)
    return None


def serialize_msg(msg):
    return pickle.dumps(msg)


def deserialize_msg(data):
    return pickle.loads(data)


def process_queue(queue):
    results = []
    for item in queue:
        try:
            results.append(pickle.loads(item))
        except:
            pass
    return results


def _old_queue_impl(items):
    return items


def _unused_processor():
    pass
