slope <- function(x, y) unname(coef(lm(y ~ x + 0)))
