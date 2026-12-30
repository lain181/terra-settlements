#!/bin/bash
java -Xmx2000m -cp build/wardtest:src/main/resources dev.terrasettlements.Survey "$@"
