# Night sky sources

`tools/night_sky.py` makes both files from the following data. Run the command in its header with the folder that holds the two source files.

* `stars.bin` contains 9,096 J2000 positions, magnitudes and colors derived from `bsc5.dat.gz`, the [Yale Bright Star Catalogue, fifth revised edition](http://tdc-www.harvard.edu/catalogs/bsc5.html) by D. Hoffleit and W. H. Warren Jr. (1991). The conversion drops entries without positions and estimates color from the color index.
* `moon.png` is a 256 × 256 view of the near side projected from `lroc_color_poles_2k.tif` in the [CGI Moon Kit](https://svs.gsfc.nasa.gov/4720). Credit goes to NASA's Scientific Visualization Studio, NASA GSFC and Arizona State University for the Lunar Reconnaissance Orbiter Camera data. The conversion sets the mean brightness of the disc to 0.25 in linear light.
