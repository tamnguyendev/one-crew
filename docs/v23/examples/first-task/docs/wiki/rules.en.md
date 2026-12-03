<a id="quy-ước-của-project-mẫu"></a>

# Conventions of the sample project

<a id="giá-trị-của-atxt"></a>

## Value of a.txt
```onecrew
{"id": "a-value", "kind": "constraint", "label": "verified", "must": true, "applies_to": ["a.txt"],
 "sources": [{"type": "file", "path": "a.txt", "revision": "HEAD"}]}
```
a.txt must contain VALUE: right — not the default. (Replace "HEAD" with commit when this convention is checked.)

<a id="hướng-đã-thử-và-loại"></a>

## Tried Directions and Types
```onecrew
{"id": "no-two-lines", "kind": "rejected", "label": "refuted", "applies_to": ["a.txt"],
 "sources": [{"type": "file", "path": "a.txt", "revision": "HEAD"}]}
```
Attempted to write a.txt to two lines; project check refused.

<a id="ghi-chú-chưa-có-nguồn"></a>

## Unverified notes
The writer thought a.txt would need to add a timestamp in the next version. (No onecrew blocks: just clues.)
