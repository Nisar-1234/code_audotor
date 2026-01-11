#!/usr/bin/env python3
"""
Setup script for AI Code Quality Auditor
"""


from setuptools import find_packages, setup

# Read README file
with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

# Read requirements
with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [
        line.strip() for line in fh if line.strip() and not line.startswith("#")
    ]

setup(
    name="ai-code-auditor",
    version="1.0.0",
    author="AI Code Auditor Team",
    author_email="team@ai-code-auditor.com",
    description="A comprehensive multi-agent AI system for analyzing code quality",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/your-org/ai-code-auditor",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Quality Assurance",
        "Topic :: Software Development :: Testing",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
    python_requires=">=3.8",
    install_requires=requirements,
    extras_require={
        "dev": [
            "pytest>=7.4.0",
            "pytest-cov>=4.1.0",
            "pytest-asyncio>=0.21.1",
            "black>=23.0.0",
            "flake8>=6.0.0",
            "isort>=5.12.0",
            "mypy>=1.5.0",
        ],
        "github": [
            "pygithub>=1.59.0",
        ],
        "sonar": [
            "sonarqube-api>=2.0.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "ai-code-auditor=main:app",
            "code-auditor=main:app",
        ],
    },
    include_package_data=True,
    package_data={
        "ai_code_auditor": [
            "prompts/*.txt",
            "config/*.yaml",
        ],
    },
    keywords=[
        "code quality",
        "static analysis",
        "ai",
        "machine learning",
        "software engineering",
        "code review",
        "testing",
        "security",
        "metrics",
        "technical debt",
    ],
    project_urls={
        "Bug Reports": "https://github.com/your-org/ai-code-auditor/issues",
        "Source": "https://github.com/your-org/ai-code-auditor",
        "Documentation": "https://ai-code-auditor.readthedocs.io/",
    },
)
