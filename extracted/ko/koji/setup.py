#!/usr/bin/env python
import os.path
from setuptools import setup

# To install all build requires:
# $ dnf install python-pip git krb5-devel gcc redhat-rpm-config \
#               glib2-devel sqlite-devel libxml2-devel python-devel \
#               openssl-devel libffi-devel


def get_version():
    cwd = os.path.dirname(__file__)
    lcls = {}
    exec(open(os.path.join(cwd, 'koji/_version.py'), 'rt').read(), None, lcls)
    return lcls['__version__']


def get_long_description():
    cwd = os.path.dirname(__file__)
    return open(os.path.join(cwd, "README.md"), "rt").read()


setup(
    name="koji",
    version=get_version(),
    description=("Koji is a system for building and tracking RPMS. The base"
                 " package contains shared libraries and the command-line"
                 " interface."),
    long_description=get_long_description(),
    long_description_content_type='text/markdown',
    include_package_data=True,
    license="LGPL-2.1-only and GPL-2.0-or-later",
    license_files=["LGPL"],
    url="https://forge.fedoraproject.org/koji/koji/",
    author='Koji developers',
    author_email='koji-devel@lists.fedorahosted.org',
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Environment :: Console",
        "Intended Audience :: Developers",
        "Natural Language :: English",
        "Programming Language :: Python :: 3",
        "Operating System :: POSIX :: Linux",
        "Topic :: Utilities"
    ],
    packages=[
        'koji',
        'koji_cli',
        'koji_cli_plugins',
    ],
    package_dir={
        'koji': 'koji',
        'koji_cli': 'cli/koji_cli',
        'koji_cli_plugins': 'plugins/cli',
    },
    package_data={
        '': ['README.md'],
    },
    # doesn't make sense, as we have only example config
    # data_files=[
    #     ('/etc', ['cli/koji.conf']),
    # ],
    scripts=[
        'cli/koji',
        'util/koji-gc',
        'util/koji-shadow',
        'util/koji-sweep-db',
        'util/kojira',
    ],
    python_requires='>=3.6',
    install_requires=[
        'defusedxml',
        'python-dateutil',
        'requests',
        'six',
    ],
    extras_require={
        'gssapi': ['requests-gssapi'],
    },
)
