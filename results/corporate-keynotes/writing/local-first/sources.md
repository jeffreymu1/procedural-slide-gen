# Local-first software

[Kleppmann et al., Local-first software (2019)](https://www.inkandswitch.com/essay/local-first/) and its [original CRDT diagram](https://www.inkandswitch.com/essay/local-first/crdt-example.png). One device appends a task. The other completes the existing task. The merge retains both operations.
Local edits work offline and are saved on the device. Devices exchange changes when connected. Concurrent edits to a replicated data type converge according to its merge rules. The example involves a list, not arbitrary conflict resolution.
