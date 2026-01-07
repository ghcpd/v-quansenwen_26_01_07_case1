from setuptools import setup, find_packages

setup(
    name="featureflipper",
    version="0.4.1",
    packages=find_packages(),
    install_requires=[
        "flask>=2.0.0",
    ],
    author="FeatureFlipper Contributors",
    description="A lightweight feature flag service",
    python_requires=">=3.7",
)
