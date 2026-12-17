CXX ?= g++
CXXFLAGS ?= -std=c++17 -O2 -Wall -Wextra -Werror

genetico: genetico.cpp
	$(CXX) $(CXXFLAGS) -o $@ $<

.PHONY: clean humo
clean:
	rm -f genetico salida-humo.xml

humo: genetico
	./genetico --file=ejemplos/input.in --o=salida-humo.xml --tm=500 --ns=1 --p=30 --ec=90 --em=2 --seed=1
