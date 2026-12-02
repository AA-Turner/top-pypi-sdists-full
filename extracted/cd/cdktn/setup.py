import json
import setuptools

kwargs = json.loads(
    """
{
    "name": "cdktn",
    "version": "0.25.2",
    "description": "Cloud Development Kit for Terraform",
    "license": "MPL-2.0",
    "url": "https://github.com/open-constructs/cdk-terrain",
    "long_description_content_type": "text/markdown",
    "author": "OpenConstructs",
    "bdist_wheel": {
        "universal": true
    },
    "project_urls": {
        "Source": "https://github.com/open-constructs/cdk-terrain.git"
    },
    "package_dir": {
        "": "src"
    },
    "packages": [
        "cdktn",
        "cdktn._jsii",
        "cdktn.testing_matchers"
    ],
    "package_data": {
        "cdktn._jsii": [
            "cdktn@0.25.2.jsii.tgz"
        ],
        "cdktn": [
            "py.typed"
        ]
    },
    "python_requires": ">=3.10",
    "install_requires": [
        "constructs>=10.6.0, <11.0.0",
        "jsii>=1.140.0, <2.0.0",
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
        "Development Status :: 4 - Beta",
        "License :: OSI Approved"
    ],
    "scripts": []
}
"""
)

with open("README.md", encoding="utf8") as fp:
    kwargs["long_description"] = fp.read()


setuptools.setup(**kwargs)
