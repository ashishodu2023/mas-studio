#!/bin/bash
# Copyright © 2025-2026 Cognizant Technology Solutions Corp, www.cognizant.com.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#
# END COPYRIGHT
# Modified for mas-studio.

# Start the hosted mas-studio UI, agent server, and login gateway.

set -euo pipefail

export LOGBRIDGE_ENABLED=false

if [ -z "${PYTHONPATH:-}" ]; then
    PYTHONPATH=$(pwd)
fi
export PYTHONPATH

echo "Starting mas-studio hosted app..."
exec python3 -u -m mas_studio.hosted.launch
