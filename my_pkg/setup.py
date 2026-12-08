from setuptools import find_packages, setup

package_name = 'my_pkg'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='m',
    maintainer_email='mohamed1293128@gmail.com',
    description='TODO: Package description',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'serial_bridge = my_pkg.serial_bridge:main',
            'arm_publisher = my_pkg.publisher:main',
            'trajectory_publisher = my_pkg.trajectory_publisher:main',
            'trajectory_test = my_pkg.trajectory_test:main',
            'pick_and_place_server = my_pkg.pick_and_place_server:main',
        ],
    },
)
