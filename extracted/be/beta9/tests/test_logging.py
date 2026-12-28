import io
import multiprocessing
import sys
import tempfile

import pytest

from beta9.logging import StdoutJsonInterceptor


def test_fileno_is_the_descriptor_of_the_stream_written_to():
    with tempfile.TemporaryFile("w+") as stream:
        with StdoutJsonInterceptor(stream, task_id="task"):
            assert sys.stdout.fileno() == stream.fileno()
            assert sys.stderr.fileno() == stream.fileno()


def test_fileno_of_a_stream_without_one_is_unsupported():
    with StdoutJsonInterceptor(io.StringIO(), task_id="task"):
        with pytest.raises(io.UnsupportedOperation):
            sys.stderr.fileno()


def test_spawned_processes_start_under_the_interceptor():
    # torch.multiprocessing.spawn starts its ranks this way. The resource
    # tracker it starts first passes sys.stderr.fileno() to its child.
    context = multiprocessing.get_context("spawn")
    with StdoutJsonInterceptor(sys.__stdout__, task_id="task"):
        process = context.Process(target=sum, args=([1, 2],))
        process.start()
        process.join(60)
    assert process.exitcode == 0
