from glob import glob

from setuptools import find_packages, setup

package_name = 'practica2_vision'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', glob('launch/*.launch.py')),
        ('share/' + package_name + '/config', glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='laboratorio',
    maintainer_email='laboratorio@todo.todo',
    description='TODO: Package description',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'visor_imagenes = practica2_vision.visor_imagenes:main',
            'captura_imagenes = practica2_vision.captura_imagenes:main',
            'corrector_imagen = practica2_vision.corrector_imagen:main',
            'webcam_bridge = practica2_vision.webcam_bridge:main',
        ],
    },
)
