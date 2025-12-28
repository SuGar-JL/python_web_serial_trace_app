from setuptools import setup, find_packages

setup(
    name="serial_trace",
    version="1.0.0",
    description="串口数据Trace系统 - 监听、解析和显示模块间交互信息",
    author="Serial Trace Team",
    packages=find_packages(),
    python_requires=">=3.8",
    install_requires=[
        "flask>=2.3.0",
        "pyserial>=3.5.0",
        "click>=8.1.0",
    ],
    entry_points={
        'console_scripts': [
            'serial-trace=serial_trace.cmd:main',
        ],
    },
    include_package_data=True,
    package_data={
        'serial_trace': [
            'static/**/*',
            'templates/**/*',
        ],
    },
)
