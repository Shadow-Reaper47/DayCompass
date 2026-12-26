#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
java -m jdk.compiler/com.sun.tools.javac.Main -d "$out" \
    android/java/org/daycompass/planner/{ReminderQueue,ExportFile}.java tests/android/*Test.java
java -cp "$out" org.daycompass.planner.ReminderQueueTest
java -cp "$out" org.daycompass.planner.ExportFileTest
