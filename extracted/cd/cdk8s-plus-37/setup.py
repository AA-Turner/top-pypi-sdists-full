import json
import setuptools

kwargs = json.loads(
    r"""
{
    "name": "cdk8s-plus-37",
    "version": "2.1.6",
    "description": "cdk8s+ is a software development framework that provides high level abstractions for authoring Kubernetes applications. cdk8s-plus-37 synthesizes Kubernetes manifests for Kubernetes 1.37.0",
    "license": "Apache-2.0",
    "url": "https://github.com/cdk8s-team/cdk8s-plus.git",
    "long_description_content_type": "text/markdown",
    "author": "Amazon Web Services",
    "bdist_wheel": {
        "universal": true
    },
    "project_urls": {
        "Source": "https://github.com/cdk8s-team/cdk8s-plus.git"
    },
    "package_dir": {
        "": "src"
    },
    "packages": [
        "cdk8s_plus_37",
        "cdk8s_plus_37._jsii",
        "cdk8s_plus_37.k8s"
    ],
    "package_data": {
        "cdk8s_plus_37._jsii": [
            "cdk8s-plus-37@2.1.6.jsii.tgz"
        ],
        "cdk8s_plus_37": [
            "py.typed"
        ]
    },
    "python_requires": ">=3.10",
    "install_requires": [
        "cdk8s>=2.68.11, <3.0.0",
        "constructs>=10.8.1, <11.0.0",
        "jsii>=1.145.0, <2.0.0",
        "publication>=0.0.3"
    ],
    "classifiers": [
        "Intended Audience :: Developers",
        "Operating System :: OS Independent",
        "Programming Language :: JavaScript",
        "Programming Language :: Python :: 3 :: Only",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
        "Programming Language :: Python :: 3.14",
        "Typing :: Typed",
        "Development Status :: 5 - Production/Stable",
        "License :: OSI Approved"
    ],
    "scripts": []
}
"""
)

with open("README.md", encoding="utf8") as fp:
    kwargs["long_description"] = fp.read()


setuptools.setup(**kwargs)
