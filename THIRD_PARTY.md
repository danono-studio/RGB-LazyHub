# Third-party software

RGB Hub itself is licensed under the GNU GPL v3 (see LICENSE). The license texts of the software below are in the
`licenses` folder of the installed program. The installer also contains:

| Component | Used for | License | Source |
| --- | --- | --- | --- |
| OpenRGB 1.1, official Windows 64-bit build, unmodified | Talks to the hardware, as a separate program | GPL-2.0-or-later | https://codeberg.org/OpenRGB/OpenRGB (tag `release_1.1`) |
| Qt 6, hidapi, libusb and PawnIO modules | Shipped inside the OpenRGB build | See each project | https://www.qt.io, https://github.com/libusb, https://github.com/namazso/PawnIO.Modules |
| openrgb-python 0.3.8 | OpenRGB SDK client | GPL-3.0 | https://github.com/jath03/openrgb-python |
| G-Helper (protocol details only) | ROG Azoth X keyboard lighting | GPL-3.0 | https://github.com/seerge/g-helper |
| CustomTkinter 5.2.2 | Interface | MIT | https://github.com/TomSchimansky/CustomTkinter |
| darkdetect 0.8.0 | Follows the light or dark mode of Windows | BSD-3-Clause | https://github.com/albertosottile/darkdetect |
| packaging | Used by CustomTkinter | Apache-2.0 or BSD-2-Clause | https://github.com/pypa/packaging |
| PyInstaller | Starts the packaged program | GPL-2.0-or-later with an exception for bundled programs | https://pyinstaller.org |
| Python 3.13 and Tcl/Tk | Runtime, with OpenSSL, libffi and zlib | PSF License, Tcl/Tk License | https://www.python.org |

RGB Hub is an independent project. It is not affiliated with OpenRGB or with any hardware manufacturer;
product names belong to their owners.
