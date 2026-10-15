#!/usr/bin/env bash
pkill -f "python3 -m duties_runtime$" && echo "Stopped." || echo "It was not running."
