# LOCKED TEST. The slope of a line through zero, y = b * x, with an answer that the US standards institute certified.
# Source: NIST Statistical Reference Datasets, NoInt1, https://www.itl.nist.gov/div898/strd/lls/data/LINKS/DATA/NoInt1.dat
# "B1  2.07438016528926". The data in noint1.csv are its 11 points.
here <- dirname(sub("^--file=", "", grep("^--file=", commandArgs(), value = TRUE)))
source(file.path(here, "..", "slope.R")) # the code that an AI writes
points <- read.csv(file.path(here, "noint1.csv"))
stopifnot(nrow(points) == 11, abs(slope(points$x, points$y) - 2.07438016528926) < 1e-12)
