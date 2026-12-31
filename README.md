# Ansible Role: rsyslog

![GitHub](https://img.shields.io/github/license/jomrr/ansible-role-rsyslog)
![GitHub last commit](https://img.shields.io/github/last-commit/jomrr/ansible-role-rsyslog)
![GitHub issues](https://img.shields.io/github/issues-raw/jomrr/ansible-role-rsyslog)
[![dev](https://img.shields.io/github/actions/workflow/status/jomrr/ansible-role-rsyslog/dev.yml?branch=dev&label=dev)](https://github.com/jomrr/ansible-role-rsyslog/actions/workflows/dev.yml?query=branch%3Adev)
[![main](https://img.shields.io/github/actions/workflow/status/jomrr/ansible-role-rsyslog/main.yml?branch=main&label=main)](https://github.com/jomrr/ansible-role-rsyslog/actions/workflows/main.yml?query=branch%3Amain)

Run rsyslog locally, forward logs to a collector or receive network messages for
Loki.

## Purpose

Install rsyslog, enable the service at boot and run the distribution's local
logging configuration. Set `rsyslog_server` to also forward the systemd journal
to a collector. The sender uses TLS on port 6514 and verifies the receiver
against the system trust store by default. A host forwarding to Loki can also
accept RELP over TLS, syslog over TLS and UDP syslog on separate listeners.

## Scope

### Managed

- The enabled rsyslog service, its GnuTLS module and the system CA certificates
  on every host.
- Rate limiting for the active rsyslog journal input.
- With a receiver configured, a forwarding drop-in, optional queueing, and any
  explicitly selected text log inputs.

### Not Managed

- Journal storage, retention and socket forwarding settings belong to
  jomrr.journald.
- Certificate issuance, firewall rules, SELinux port assignments and
  distribution-owned local logging rules.

## Requirements

- Forwarding uses the packaged include of `/etc/rsyslog.d/*.conf`. AlmaLinux and
  Fedora provide the imjournal input in their main configuration.
- TLS and plain TCP use RFC 5424 messages with octet-counted framing. Configure
  plain TCP receivers for RFC 6587 octet counting. When the sender trusts only
  the root CA, the TLS receiver must present its leaf certificate followed by
  every required intermediate.
- For mutual TLS, provision the client certificate chain and matching private
  key on the sender. Allow rsyslog to read the files and restrict key access to
  its service identity and administrators. Configure the receiver to require
  client certificates and authorize the intended senders.
- RELP uses rsyslog-relp on Debian and Red Hat systems and rsyslog-module-relp
  on openSUSE. RELP listeners use GnuTLS when every RELP listener restricts
  client names with permitted_peers. Otherwise imrelp uses OpenSSL for all RELP
  listeners on that host. This supports optional client certificates and avoids
  a certificate validation bug in the GnuTLS certvalid mode of librelp before
  1.14.0. With OpenSSL, use librelp 1.13.0 or later to prevent a double close
  from disrupting disk queue reads. Provision the listener keys, open the
  required ports and configure SELinux before enabling the inputs.
- Loki forwarding requires rsyslog 8.2604.0 or later with omhttp for HTTP 429
  handling. Fedora, AlmaLinux and openSUSE include the module in rsyslog. On
  Debian and Ubuntu the role installs rsyslog-http from configured sources if
  the module is missing. The standard Debian 13 and Ubuntu 26.04 repositories do
  not supply it. Provide a compatible package source before enabling Loki there.

## Dependencies

```yaml
collections:
  - name: community.general
    version: '>=12.0.0'
  - name: ansible.posix
    version: '>=2.0.0'
  - name: containers.podman
    version: '>=1.7.0'
```

## Role Variables

### `rsyslog_backup`

Type: `bool`. Required: `false`.

Back up managed files before changing their contents, including the Red Hat
journal input configuration.

Default:

```yaml
rsyslog_backup: true
```

### `rsyslog_server`

Type: `str`. Required: `false`.

A receiver hostname or IP address enables forwarding. Omit the variable or
supply an empty string for local operation.

### `rsyslog_forward_only`

Type: `bool`. Required: `false`.

When forwarding is enabled, stop all messages in the default ruleset before the
distribution's local logging rules.
During an outage, the selected buffering mode retains records in the forwarding
queue or in the original inputs.

Default:

```yaml
rsyslog_forward_only: false
```

### `rsyslog_imjournal_state_file`

Type: `path`. Required: `false`.

Absolute imjournal cursor file. An empty value preserves the existing
distribution or role path.
When the path changes, the role stops rsyslog and transfers the last saved
cursor before starting it again.
A custom directory under /run is created at boot and survives service restarts.

Default:

```yaml
rsyslog_imjournal_state_file: ''
```

### `rsyslog_imjournal_fsync`

Type: `bool`. Required: `false`.

Synchronize each imjournal cursor checkpoint to disk to protect it against
corruption after a crash. A cursor on tmpfs remains volatile.
The durable forwarding mode also enables this setting.

Default:

```yaml
rsyslog_imjournal_fsync: false
```

### `rsyslog_imjournal_ratelimit_interval`

Type: `int`. Required: `false`.

Rate-limit window in seconds for the rsyslog journal input. Set to 0 to disable
its rate limit.

Default:

```yaml
rsyslog_imjournal_ratelimit_interval: 600
```

### `rsyslog_imjournal_ratelimit_burst`

Type: `int`. Required: `false`.

Maximum number of journal records accepted per window. Ignored when the interval
is 0.

Default:

```yaml
rsyslog_imjournal_ratelimit_burst: 20000
```

### `rsyslog_transport`

Type: `str`. Required: `false`.

Send RFC 5424 over TLS, TCP or mutually authenticated RELP, or post single
records to the Loki HTTPS API.

Default:

```yaml
rsyslog_transport: tls
```

### `rsyslog_port`

Type: `int`. Required: `false`.

Override the destination port. The default is 6514 for TLS, 514 for TCP, 2514
for RELP and 3100 for Loki.

### `rsyslog_resume_interval`

Type: `int`. Required: `false`.

Initial interval in seconds between attempts to resume a suspended forwarding
action. Retries remain unlimited.

Default:

```yaml
rsyslog_resume_interval: 30
```

### `rsyslog_keepalive`

Type: `bool`. Required: `false`.

Enable TCP keepalive probes on the forwarding connection for both TLS and plain
TCP.

Default:

```yaml
rsyslog_keepalive: false
```

### `rsyslog_keepalive_time`

Type: `int`. Required: `false`.

Idle time in seconds before the first probe when keepalive is enabled. Use 1 to
32767, or 0 for the kernel default.

Default:

```yaml
rsyslog_keepalive_time: 0
```

### `rsyslog_keepalive_interval`

Type: `int`. Required: `false`.

Seconds between unanswered probes when keepalive is enabled. Use 1 to 32767, or
0 for the kernel default.

Default:

```yaml
rsyslog_keepalive_interval: 0
```

### `rsyslog_keepalive_probes`

Type: `int`. Required: `false`.

Number of unanswered probes before Linux closes the connection. Use 1 to 127, or
0 for the kernel default, when keepalive is enabled.

Default:

```yaml
rsyslog_keepalive_probes: 0
```

### `rsyslog_ca_file`

Type: `path`. Required: `false`.

Absolute path to a readable PEM trust bundle on the sender. An empty value uses
the platform trust bundle.

Default:

```yaml
rsyslog_ca_file: ''
```

### `rsyslog_client_cert_file`

Type: `path`. Required: `false`.

Absolute path to the sender's PEM certificate chain for mutual TLS. Set together
with rsyslog_client_key_file.

Default:

```yaml
rsyslog_client_cert_file: ''
```

### `rsyslog_client_key_file`

Type: `path`. Required: `false`.

Absolute path to the matching PEM private key on the sender.

Default:

```yaml
rsyslog_client_key_file: ''
```

### `rsyslog_permitted_peers`

Type: `list`. Required: `false`.

TLS or RELP receiver identities, defaulting to a list containing rsyslog_server.
Loki checks the hostname in rsyslog_server.

### `rsyslog_min_severity`

Type: `str`. Required: `false`.

Least urgent severity forwarded. For example, warning includes emerg through
warning.

Default:

```yaml
rsyslog_min_severity: info
```

### `rsyslog_excluded_programs`

Type: `list`. Required: `false`.

Skip remote forwarding for journal and file records whose rsyslog programname
exactly matches a listed name. Matching is case-sensitive.

Default:

```yaml
rsyslog_excluded_programs: []
```

### `rsyslog_backpressure`

Type: `bool`. Required: `false`.

Forward synchronously and keep the backlog in the source journal and text files.
Mutually exclusive with rsyslog_durable.

Default:

```yaml
rsyslog_backpressure: false
```

### `rsyslog_durable`

Type: `bool`. Required: `false`.

Use a synchronous disk queue with one worker and a checkpoint per record.
Synchronize imjournal state writes to disk. Each durable action queue allows up
to 2147483647 records, subject to rsyslog_queue_max_disk_space.

Default:

```yaml
rsyslog_durable: false
```

### `rsyslog_queue_max_disk_space`

Type: `str`. Required: `false`.

Disk budget for a buffered forwarding queue. Supply a positive byte count or an
rsyslog size such as 256m. Unused with backpressure.

Default:

```yaml
rsyslog_queue_max_disk_space: 256m
```

### `rsyslog_platform_files`

Type: `list`. Required: `false`.

Absolute paths or glob patterns for active platform logs, such as
/var/log/dpkg.log.

Default:

```yaml
rsyslog_platform_files: []
```

### `rsyslog_additional_files`

Type: `list`. Required: `false`.

Each entry is an absolute path or glob pattern, or a mapping with a required
path and optional tag, facility, startmsg_regex and timestamp. All matches share
the configured tag and facility. The defaults are the basename of the configured
path or pattern and local0. The first mapping for a path takes precedence over
plain path entries.
timestamp.format selects access, apache_error, nginx_error, sssd or iso8601.
Optional regex selects capture group 1 of a POSIX extended expression, or field
selects a top-level JSON key. timezone defaults to UTC for timestamps without an
offset. Unparseable records retain the imfile read time.
The sssd format recognizes ordinary and asterisk-prefixed backtrace lines,
including space-padded single-digit hours and optional microseconds.
startmsg_regex is a POSIX extended expression matching the first line of each
multiline record. An idle record flushes after five seconds.

Default:

```yaml
rsyslog_additional_files: []
```

### `rsyslog_listeners`

Type: `list`. Required: `false`.

Network inputs for a durable Loki receiver. Each input runs its own RainerScript
before forwarding.

Default:

```yaml
rsyslog_listeners: []
```

### `rsyslog_lookup_tables`

Type: `list`. Required: `false`.

Named string lookup tables for local and network rules.

Default:

```yaml
rsyslog_lookup_tables: []
```

### `rsyslog_local_rules`

Type: `str`. Required: `false`.

Trusted RainerScript applied to local journal and file records after the
forwarding filters.

Default:

```yaml
rsyslog_local_rules: ''
```

### `rsyslog_loki_timestamp`

Type: `str`. Required: `false`.

Use the reported event time or the time this host received the record for Loki.

Default:

```yaml
rsyslog_loki_timestamp: reported
```

## Managed Files

- `/etc/rsyslog.conf`
- `/etc/rsyslog.d/00-imjournal.conf`
- `/etc/rsyslog.d/01-central.conf`
- `/etc/rsyslog.d/central-timezones.json`
- `/etc/rsyslog.d/central-lookup-*.json`
- `/etc/tmpfiles.d/rsyslog-journal-cursor.conf`
- `/etc/apparmor.d/rsyslog.d/central-forwarding`
- `/usr/local/sbin/rsyslog-validate-snippet`

## Check Mode

Check mode previews changes on hosts with the rsyslog package and service
account already installed.

## Service Behavior

Removing rsyslog_server or setting it to an empty string removes the role's
forwarding drop-in and Ubuntu AppArmor extension. The validation helper is
removed when no managed rsyslog drop-in needs it. rsyslog continues running with
the local rules. The role validates the assembled configuration before starting
the service. Applying the same settings again keeps the running service in
place.

### Handlers

- Validate the assembled configuration and restart rsyslog when the managed
  configuration or journal access changes.

## Operational Notes

- Set `rsyslog_transport: relp` to send RFC 5424 records to one TLS endpoint on
  port 2514 by default. Supply both client PEM files. The sender checks the
  server against rsyslog_permitted_peers and retries outages indefinitely. Use a
  shared address for external failover. With rsyslog_backpressure, unread
  records remain in the journal and files while the destination is unavailable.
  RELP allows transactions in flight and reconnects may replay records.
- Configure rsyslog_listeners together with `rsyslog_transport: loki`,
  rsyslog_server and `rsyslog_durable: true`. Each listener runs its rules
  synchronously before entering the shared forward-loki disk queue. A RELP
  acknowledgement covers acceptance by the relay. The disk queue holds records
  while Loki is offline. Once rsyslog_queue_max_disk_space is exhausted, records
  can be lost even if acknowledged. Size the disk budget for the expected
  outage.
- On rsyslog 8.2604.x, stopping the relay during a Loki outage can lose the HTTP
  transaction in flight, even after RELP acknowledgement and a synchronous disk
  write. Upstream fixed this in 8.2606.0. Receivers support 8.2604.0. Molecule
  tests a restart during an outage on 8.2606.0 and later.
- Each RELP or TLS input requires cert_file and key_file. By default it checks
  client certificates against ca_file or the system bundle. Set permitted_peers
  to restrict certificate names, or require_client_cert to false to accept
  unauthenticated clients. UDP provides no authentication or delivery guarantee.
- Listener rules and rsyslog_local_rules are trusted RainerScript. Local rules
  run after the severity and program filters. Use lookup("sites", $fromhost-ip)
  for an inventory string table. Set string fields under $!labels for the
  complete Loki label set and under $!metadata for optional structured metadata.
  Omit $!labels to keep host, app and severity. Loki must accept structured
  metadata when used. Use stop to discard a record before the shared output.
- In a listener rule, set `$!message` to replace the text sent to Loki. If
  unset, Loki receives the original `$msg`. The original message can still be
  present in the relay's disk queue. Drain forward-loki before upgrading a
  receiver from a version that queued records without `$!message`.
- Set `rsyslog_loki_timestamp: received` to use the relay's reception time
  instead of the reported timestamp or parsed file event time. The default is
  reported. Each listener inherits this setting unless its `loki_timestamp`
  selects `reported` or `received` for that input.
- With rsyslog_backpressure enabled, rsyslog calls the forwarding action
  synchronously. A suspended output retries indefinitely while the input waits.
  The retained journal and original files hold the unread backlog. For Loki each
  reader waits for one HTTPS request per line (batch="off"); request latency
  limits throughput. HTTP responses classified as permanent failures can still
  discard a record. TCP and TLS syslog have no receiver acknowledgement.
- Backpressure sets the main queue to Direct. This keeps imjournal's single
  reader, its cursor file and the distribution's local rules. Other inputs using
  the default ruleset also execute synchronously. Red Hat local file writes
  following the forwarding rule can wait for the receiver. Selected file inputs
  use explicit Direct rulesets and submit one line at a time.
- Set rsyslog_imjournal_ratelimit_interval to 0 so imjournal can catch up
  without discarding bursts. The journal must retain the entire outage plus
  catch-up time. A volatile journal and cursors under /run disappear at reboot.
  With rsyslog_forward_only disabled the distribution's local logging can still
  write journal or socket records to disk.
- rsyslog_imjournal_state_file selects the absolute journal cursor path. An
  empty value keeps the packaged Red Hat setting (normally
  /var/lib/rsyslog/imjournal.state), or the existing role path
  /var/spool/rsyslog/central/imjournal.state elsewhere. Choose a dedicated
  directory such as /run/rsyslog. The role creates it at boot through
  tmpfiles.d; stopping and restarting the service leaves it intact. Other parent
  directories must be writable by rsyslog. When the configured path changes, the
  role stops rsyslog, copies its final journal checkpoint to the new location
  and starts the service before removing the old cursor. This includes moves
  between persistent storage and /run, and moves back to the default path. With
  upstream defaults, a missing or invalid cursor makes imjournal read the
  retained journal from the beginning. Enabling IgnorePreviousMessages makes it
  skip to the end in that case. imfile keeps its read positions in the role's
  persistent state directory because the monitored log files survive reboots.
  This directory is /var/lib/rsyslog/central on Red Hat and
  /var/spool/rsyslog/central on the other supported platforms. When upgrading a
  sender that kept imfile positions beside its journal cursor, the role stops
  rsyslog and copies the final positions into the persistent directory before
  restarting it. If both directories hold a position for the same file, the copy
  from the previously active directory takes precedence. The previous directory
  retains its copies. Positions already lost when tmpfs was cleared cannot be
  recovered. Drain old forwarding spools before switching to synchronous
  forwarding.
- Journal checkpoints normally leave up to PersistStateInterval minus one
  completed entries since the last checkpoint. A crash between delivery and
  checkpoint can replay additional records. Enable rsyslog_imjournal_fsync to
  flush each cursor checkpoint to persistent storage even with backpressure.
  This protects the cursor against corruption after a crash or power failure. A
  cursor on tmpfs under /run still disappears at reboot. A stop with a line in
  flight can advance the saved position past an unacknowledged line. The Loki
  outage test writes 5000 journal records and 5000 file lines. It stops the
  sender, checks successful service deactivation, starts it with the receiver
  still offline and rotates the open file by renaming and creating a new file.
  From systemd's stop request to successful deactivation, the Loki senders took
  2.007 seconds on Fedora, 2.008 on AlmaLinux, 2.011 on openSUSE Leap and 2.006
  on openSUSE Tumbleweed. Debian and Ubuntu each stopped in 1.003 seconds with a
  suspended TLS action. Their configured repositories did not provide omhttp. On
  all four Loki senders, the receiver got journal records 1 through 5000 and
  file lines 2 through 5000 across both inodes, each in producer order without
  duplicates. The first file line was in flight at shutdown. The spool directory
  gained no forwarding files. Keep rotated files available until the reader
  catches up. A restart after a rename can leave the unread tail outside a
  monitored path.
- Each durable forwarding queue uses queue.size=2147483647, the largest message
  count rsyslog accepts. Its byte budget is rsyslog_queue_max_disk_space. The
  first limit reached bounds each spool. Rsyslog may warn about the large count
  when parsing the configuration.
- The Loki transport posts one JSON record per HTTPS request to
  /loki/api/v1/push. It verifies the receiver certificate against
  rsyslog_ca_file or the distribution bundle and checks the hostname against
  rsyslog_server. Client certificates are optional. Each stream uses the short
  host name, full app name and numeric severity. Its decimal timestamp is Unix
  epoch nanoseconds, using the parsed file event time or timereported,
  preserving up to nine fractional digits.
- Loki uses batch="off" because omhttp can replay only the last record of a
  failed batch (rsyslog issue 2420). Transport errors, HTTP 429 and server
  errors suspend the action and are retried indefinitely in queue order.
  Redirects and other client errors are permanent. A lost HTTP acknowledgement
  can result in duplicate delivery.
- Drain forwarding queues before switching transports. Loki uses forward-loki
  and RELP uses forward-relp. The forward and forward-event spools belong to
  omfwd. Pending messages are not migrated between transports.
- Set rsyslog_durable to true to use a disk queue with one worker, synchronous
  writes and a checkpoint for each record. This trades throughput for crash
  resilience. It also synchronizes imjournal state-file writes at the configured
  persistence interval. On Red Hat the role restores the distribution's original
  imjournal FSync setting when both rsyslog_durable and rsyslog_imjournal_fsync
  are false. The default queue is memory-backed with disk assistance. Both modes
  use rsyslog_queue_max_disk_space per queue.
- TCP keepalive is off by default. With 60 seconds of idle time, a 15-second
  interval and 4 unanswered probes, Linux can detect an unreachable peer on an
  idle forwarding connection in about 2 minutes. Subsequent delivery uses
  omfwd's existing retry queue. If the TCP send queue already holds
  unacknowledged data, TCP retransmission timers determine when the connection
  fails.
- On the collector host, set `rsyslog_excluded_programs: [loki]` to keep Loki's
  own messages in the local journal and avoid sending them back to Loki. The
  filter compares the rsyslog `programname` before queuing a message for
  forwarding. For text file inputs, rsyslog derives this name from the input
  tag.
- By default imjournal accepts 20000 records per 600 seconds. Records it
  discards never reach the forwarding queue. Set
  `rsyslog_imjournal_ratelimit_interval: 0` to read without this limit, or tune
  `rsyslog_imjournal_ratelimit_burst` for a finite window.
- Each parameter at its default is omitted. On AlmaLinux and Fedora, the
  distribution loads imjournal and then reads the role's rate-limit overrides
  from `/etc/rsyslog.d/00-imjournal.conf` in both local and forwarding mode.
  Restoring both defaults removes this drop-in. On Debian, Ubuntu and openSUSE,
  the role sets overrides on its own imjournal module when forwarding is
  enabled. Journald has its own rate limits.
- Journal forwarding uses imjournal directly, even with ForwardToSyslog
  disabled. By default, Red Hat also writes journal events to files such as
  /var/log/messages and /var/log/secure. Debian and Ubuntu can write copies from
  socket and kernel inputs. Adding those files as forwarding inputs can
  duplicate events at the collector.
- Set `rsyslog_forward_only: true` together with `rsyslog_server` for a pure
  forwarder. After journal forwarding, all messages in the default ruleset stop
  before subsequent rules, including socket and kernel messages and records
  below the forwarding severity threshold. Journald keeps its configured
  retention. The selected buffering mode applies to both journal and file
  records. Removing the receiver restores the distribution's local logging.
- File collection is opt-in on every platform. To forward DNF, APT or Zypper
  logs, list the active files in rsyslog_platform_files for the relevant
  inventory group. imfile assigns severity info; a threshold of notice or higher
  urgency omits file records.
- imfile matches `*`, `?` and bracket expressions such as `[0-9]` or `[!ab]` in
  directory and file names. Set a tag on the pattern to give every matching file
  the same sender tag. For example, `/var/log/sssd/*.log` can use `sssd`.
- Set startmsg_regex on a file input to a POSIX extended expression matching the
  first line of each record. imfile groups following lines until the next match
  or five seconds of inactivity. The entire record must fit within the sender
  and receiver message size limits.
- With rsyslog_listeners configured, the receiver preserves line breaks and tabs
  in each Loki entry. The parser settings apply to the entire rsyslog process.
  Other inputs using the syslog parser also retain control characters and
  trailing line feeds. Use RELP or octet-counted framing for multiline records
  over TLS.
- Set an input's timestamp.format to access (Apache or nginx), apache_error,
  nginx_error, sssd or iso8601 to put the event time in the RFC 5424 header. The
  message body retains the original line. The standard log layouts work
  directly. For a different location, set timestamp.regex to a POSIX extended
  expression whose first capture group contains the entire timestamp, or set
  timestamp.field to a top-level JSON key such as @timestamp. Each file must
  contain one event per line.
- With timestamp.format set to sssd, the default regex reads both ordinary log
  lines and backtrace lines marked with an asterisk. It accepts the space SSSD
  uses to pad hours before 10:00 and preserves microseconds when
  debug_microseconds is enabled.
- An offset in the line takes precedence. For timestamps without one,
  timestamp.timezone accepts UTC (default), a signed offset such as +05:30 or an
  IANA name such as Europe/Berlin. For named zones, the Ansible controller needs
  tzdata and zdump with -i support. Run the role again after a timezone database
  update. During the repeated autumn hour the earlier instant is used.
  Nonexistent local times, invalid dates, missing fields and unconfigured inputs
  use the imfile read time. RFC 5424 carries up to six fractional digits.
- With TLS or TCP, enabling or removing the last timestamp parser switches the
  forwarding spool. Pending records drain with their original header format.
  During a switch with a backlog, both spools can use disk space up to
  rsyslog_queue_max_disk_space each.
- Select newline-delimited text files readable by the service. SELinux may deny
  reads by syslogd_t for nonstandard paths or labels. Check recent audit denials
  on the sender with `ausearch -m avc -ts recent | grep rsyslog`.
- The disk queue retries delivery during an outage. Disabling forwarding
  preserves queued messages and input positions. Re-enabling uses that state, so
  pending messages can go to the newly configured receiver. On Ubuntu, syslog
  retains any systemd-journal group membership previously granted for journal
  access.

## Supported Platforms

| OS Family | Distribution | Version | Container Image |
| --------- | ------------ | ------- | --------------- |
| RedHat | AlmaLinux | latest | [jomrr/molecule-almalinux:latest](https://hub.docker.com/r/jomrr/molecule-almalinux) |
| Debian | Debian | latest | [jomrr/molecule-debian:latest](https://hub.docker.com/r/jomrr/molecule-debian) |
| RedHat | Fedora | latest | [jomrr/molecule-fedora:latest](https://hub.docker.com/r/jomrr/molecule-fedora) |
| Suse | OpenSuse Leap | latest | [jomrr/molecule-opensuse-leap:latest](https://hub.docker.com/r/jomrr/molecule-opensuse-leap) |
| Suse | OpenSuse Tumbleweed | latest | [jomrr/molecule-opensuse-tumbleweed:latest](https://hub.docker.com/r/jomrr/molecule-opensuse-tumbleweed) |
| Debian | Ubuntu | latest | [jomrr/molecule-ubuntu:latest](https://hub.docker.com/r/jomrr/molecule-ubuntu) |

## Example Playbook

### Run the local syslog service

```yaml
---
- name: Enable local logging
  hosts: all
  roles:
    - role: jomrr.rsyslog
```

### Forward the journal over TLS with TCP keepalive

```yaml
---
- name: Configure central logging
  hosts: all
  roles:
    - role: jomrr.rsyslog
      rsyslog_server: logs.example.org
      rsyslog_keepalive: true
      rsyslog_keepalive_time: 60
      rsyslog_keepalive_interval: 15
      rsyslog_keepalive_probes: 4
```

### Send journal records and multiline files to one RELP destination

```yaml
---
- name: Send with mutual TLS and source buffering
  hosts: app_servers
  roles:
    - role: jomrr.rsyslog
      rsyslog_transport: relp
      rsyslog_server: relay.example.org
      rsyslog_client_cert_file: /etc/rsyslog.d/pki/client.pem
      rsyslog_client_key_file: /etc/rsyslog.d/pki/client.key
      rsyslog_backpressure: true
      rsyslog_imjournal_ratelimit_interval: 0
      rsyslog_additional_files:
        - path: /var/log/myapp/events.log
          tag: myapp
          startmsg_regex: '^[0-9]{4}-[0-9]{2}-[0-9]{2} '
```

### Route network and local events to Loki

```yaml
---
- name: Receive logs on separate ports
  hosts: relays
  roles:
    - role: jomrr.rsyslog
      rsyslog_transport: loki
      rsyslog_server: loki.example.org
      rsyslog_durable: true
      rsyslog_loki_timestamp: received
      rsyslog_lookup_tables:
        - name: sites
          entries: { "192.0.2.10": west }
          nomatch: unknown
      rsyslog_local_rules: 'set $!labels!source = "relay";'
      rsyslog_listeners:
        - name: applications
          transport: relp
          address: 192.0.2.1
          port: 2514
          cert_file: /etc/rsyslog.d/pki/relay.pem
          key_file: /etc/rsyslog.d/pki/relay.key
          ca_file: /etc/rsyslog.d/pki/clients.pem
          permitted_peers: [app.example.org]
          loki_timestamp: reported
          rules: |
            set $!message = replace($msg, "key=example", "key=[redacted]");
            set $!labels!site = lookup("sites", $fromhost-ip);
            set $!labels!app = $programname;
            set $!metadata!host = $hostname;
        - name: syslog
          transport: tls
          address: 192.0.2.1
          port: 6514
          cert_file: /etc/rsyslog.d/pki/relay.pem
          key_file: /etc/rsyslog.d/pki/relay.key
          require_client_cert: false
        - name: devices
          transport: udp
          address: 192.0.2.1
          port: 514
          rules: 'set $!labels!source = "devices";'
```

### Send journal records to the Loki HTTPS push endpoint

```yaml
---
- name: Forward to Loki with synchronous disk buffering
  hosts: all
  roles:
    - role: jomrr.rsyslog
      rsyslog_server: loki.example.org
      rsyslog_transport: loki
      rsyslog_durable: true
```

### Use the journal as the local record and buffer remote delivery

```yaml
---
- name: Configure a pure forwarder
  hosts: all
  roles:
    - role: jomrr.rsyslog
      rsyslog_server: logs.example.org
      rsyslog_forward_only: true
      rsyslog_imjournal_ratelimit_interval: 0
```

### Authenticate a sender and select application logs

```yaml
---
- name: Forward application and system logs
  hosts: app_servers
  roles:
    - role: jomrr.rsyslog
      rsyslog_server: 192.0.2.10
      rsyslog_permitted_peers: [logs.internal.example.org]
      rsyslog_ca_file: /etc/ssl/certs/internal-logging-ca.pem
      rsyslog_client_cert_file: /etc/rsyslog.d/pki/sender.pem
      rsyslog_client_key_file: /etc/rsyslog.d/pki/sender.key
      rsyslog_queue_max_disk_space: 512m
      rsyslog_additional_files:
        - /var/log/myapp/events.log
        - path: /var/log/sssd/*.log
          tag: sssd
          facility: local1
          timestamp: { format: sssd, timezone: Europe/Berlin }
        - path: /var/log/nginx/access.log
          timestamp: { format: access }
        - path: /var/log/myapp/events.jsonl
          timestamp: { format: iso8601, field: '@timestamp' }
```

### Use volatile source buffering with a Loki receiver

```yaml
---
- name: Forward synchronously from the retained journal and log files
  hosts: all
  roles:
    - role: jomrr.rsyslog
      rsyslog_server: logs.example.org
      rsyslog_transport: loki
      rsyslog_backpressure: true
      rsyslog_forward_only: true
      rsyslog_imjournal_ratelimit_interval: 0
      rsyslog_imjournal_state_file: /run/rsyslog/journal.state
```

## References

- [Journal input](https://docs.rsyslog.com/doc/configuration/modules/imjournal.html)
- [Invalid journal cursors](https://docs.rsyslog.com/doc/reference/parameters/imjournal-ignorenonvalidstatefile.html)
- [Text file input](https://docs.rsyslog.com/doc/configuration/modules/imfile.html)
- [Remote forwarding](https://docs.rsyslog.com/doc/configuration/modules/omfwd.html)
- [HTTP output](https://docs.rsyslog.com/doc/configuration/modules/omhttp.html)
- [Transactional queue shutdown fix in rsyslog 8.2606.0](https://github.com/rsyslog/rsyslog/blob/v8.2606.0/ChangeLog)
- [RELP output](https://docs.rsyslog.com/doc/configuration/modules/omrelp.html)
- [RELP input](https://docs.rsyslog.com/doc/configuration/modules/imrelp.html)
- [librelp OpenSSL socket ownership fix](https://github.com/rsyslog/librelp/pull/292)
- [librelp TLS fixes](https://github.com/rsyslog/librelp/blob/main/ChangeLog)
- [Batch retry behavior](https://github.com/rsyslog/rsyslog/issues/2420)
- [Syslog over TCP](https://www.rfc-editor.org/rfc/rfc6587.html)

## Author

[Jonas Mauer](https://github.com/jomrr)

## License

This project is licensed under the MIT License.
See [LICENSE](LICENSE) for the full license text.

Copyright (c) 2026 Jonas Mauer.
