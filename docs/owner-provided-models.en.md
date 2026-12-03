<a id="danh-sách-model-chủ-cấp"></a>

# Models made available by the owner

<a id="cách-ghi"></a>

## How to Record

Contracts may have a high - level key `models`, in the form `{provider: [model, ...]}`:

```json
"models": {
  "codex": ["gpt-6-astra"],
  "claude": ["claude-sonnet-5-5", "claude-haiku-5-5"]
}
```

Provider is `claude`, `codex` or `kiro`; each provider specifies 1 to 20 models, not identical. The list is sealed with the contract when the owner approves.

Without `models` key, everything runs as before, with no limits and no warnings.

<a id="chỗ-bị-từ-chối-khi-có-danh-sách"></a>

## Places denied when listing

- `plan propose`, `plan amend`, `plan lint`: the control of the marker or advisor (`advisor`) using the off-list model.
- Internal plan fixes (including bug fixes, replanning, test preparation): whether the child pins the model off the list, or not pin `executor`. Integrations must also pin.
- Calls to the root's measurement model (controller, including private labeled calls): rejected before creating jobs or counting calls. The list only receives `claude`, `codex`, `kiro`, so the root has a list that cannot use Jev advice.
- `plan advise`: rejected before calling, no record.

The refusal states the provider, model and list.

<a id="so-nguyên-văn"></a>

## Original text

The model is compared verbatim, in accordance with the provider: case sensitive, prefixed or suffixed, or written under another provider are models outside the list.

<a id="đổi-danh-sách"></a>

## Change list

The list is only changed to `amend` and the master approves it. The internal plan must be revised after that before it can be run again.

<a id="tính-khác-hãng-khi-qua-kiro"></a>

## It’s different when passing through Kiro.

Kiro runs on many models, so the model is calculated by model (`claude-*`, `gpt-*`, `gemini-*`...):

- The writer goes through Kiro: the company that is the writer's model.
- The reviewer is `kiro`: the brand is the brand of the reviewer's model.
- Model with no carrier (e.g. `auto`): level is `unknown_author_vendor`, even if the controlling party is unknown; note clearly states which side.
- Same brand, same model, or same brand without knowing the model the writer: no.

The level is written as the weaker level between the old and this one, so it is never looser than before. QC old (v1) remains the same.

<a id="điều-không-kiểm-được"></a>

## Something that cannot be controlled/regulated

- The model checklist is required, not the actual Kiro model: Kiro does not report the used model.
- Old line outside engine v2 (old job sending, QC old) not checked list.
