# The Ogg Vorbis decoder

`ogg_file.blood` and `ogg_vorbis_file.c` belong to the engine. The folders `libogg` and `libvorbis` hold unchanged files of the official releases of the Xiph.Org Foundation from downloads.xiph.org. Only the macOS build compiles them (`c_sources` in `package.blood`).

| Library | Version | Archive | SHA-256 |
|---|---|---|---|
| libogg | 1.3.6 | https://downloads.xiph.org/releases/ogg/libogg-1.3.6.tar.gz | `83e6704730683d004d20e21b8f7f55dcb3383cdf84c0daedf30bde175f774638` |
| libvorbis | 1.3.7 | https://downloads.xiph.org/releases/vorbis/libvorbis-1.3.7.tar.gz | `0e982409a9c3fc82ee06e08205b1355e5c6aa4c36bca58146ef399621b0ce5ab` |

Of libogg there are both source files and the headers. Of libvorbis there are the sources that `lib/Makefile.am` lists for the library, `vorbisfile.c` and the headers that they include. The decoder and the encoder share `block.c`, `info.c` and `registry.c`, so the linker needs the encoder's files too. The presets of the encoder (`vorbisenc.c`, `books`, `modes`), the tests, the tools and the AUTHORS files are left out.

Both libraries have a licence like that of BSD. A game that ships the engine must name the copyright: the texts are `libogg/COPYING` and `libvorbis/COPYING`.
