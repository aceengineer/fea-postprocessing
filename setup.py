# ABOUTME: Package setup configuration for fea-postprocessing.
# ABOUTME: Enables pip installation and defines package metadata.

"""
Setup script for FEA Post-Processing Library.
"""

from pathlib import Path
from setuptools import setup, find_packages


# Read long description from README
readme_path = Path(__file__).parent / "README.md"
long_description = readme_path.read_text(encoding="utf-8") if readme_path.exists() else ""


setup(
    name="fea-postprocessing",
    version="0.1.0",
    author="AceEngineer",
    author_email="contact@aceengineer.com",
    description="FEA post-processing library for stress analysis and reporting",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/aceengineer/fea-postprocessing",
    project_urls={
        "Bug Tracker": "https://github.com/aceengineer/fea-postprocessing/issues",
        "Documentation": "https://github.com/aceengineer/fea-postprocessing#readme",
    },
    packages=find_packages(exclude=["tests", "tests.*", "examples"]),
    python_requires=">=3.10",
    install_requires=[
        "pandas>=2.0.0",
        "plotly>=5.15.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-cov>=4.0.0",
            "black>=23.0.0",
            "isort>=5.12.0",
            "mypy>=1.0.0",
        ],
    },
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Science/Research",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Scientific/Engineering",
        "Topic :: Scientific/Engineering :: Physics",
        "Typing :: Typed",
    ],
    keywords=[
        "fea",
        "finite element analysis",
        "stress analysis",
        "nastran",
        "post-processing",
        "engineering",
        "structural analysis",
    ],
    entry_points={
        "console_scripts": [
            "fea-post=examples.process_results:main",
        ],
    },
)
