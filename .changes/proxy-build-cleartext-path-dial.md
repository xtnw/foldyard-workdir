---
section: Fixed
bump: patch
---

- **An image build's path grant now lets a plain-HTTP fetch through instead of 502.** A build that
  reaches a host granted for one path — apt fetching `http://archive.ubuntu.com/ubuntu/…` after
  `fy up` offered that path — had its read let through by the wall, then lost the build's grant when
  the proxy judged the connection's dial: the dial was re-checked as the box's and refused before
  any socket, so the client got mitmproxy's own `502 Bad Gateway`. A refused dial is now logged as
  the build's, too, so the build gate offers that host rather than reporting nothing.
