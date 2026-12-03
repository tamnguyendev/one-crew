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

If the contract omits `models`, the model-list check is inactive. Other contract limits still apply.

<a id="chỗ-bị-từ-chối-khi-có-danh-sách"></a>

## Places denied when listing

- Plan lint, proposal and amendment reject a reviewer or advisor model outside the grant.
- Each internal worker and integration node must pin an executor and an allowed model, including repair and replanning nodes.
- The root checks metered model calls before job creation or charging. Jev cannot serve as advisor under this allowlist.
- `plan advise`: rejected before calling, no record.

The refusal states the provider, model and list.

<a id="so-nguyên-văn"></a>

## Original text

The model is compared verbatim, in accordance with the provider: case sensitive, prefixed or suffixed, or written under another provider are models outside the list.

<a id="đổi-danh-sách"></a>

## Change list

Changing the list requires an amendment and fresh owner approval. Revise the internal plan before resuming it.

<a id="tính-khác-hãng-khi-qua-kiro"></a>

## It’s different when passing through Kiro.

Kiro runs on many models, so the model is calculated by model (`claude-*`, `gpt-*`, `gemini-*`...):

- The writer goes through Kiro: the company that is the writer's model.
- The reviewer is `kiro`: the brand is the brand of the reviewer's model.
- Model with no carrier (e.g. `auto`): level is `unknown_author_vendor`, even if the controlling party is unknown; note clearly states which side.
- The independence check refuses a same-model review or a same-vendor review prohibited by the policy.

The level is written as the weaker level between the old and this one, so it is never looser than before. QC old (v1) remains the same.

<a id="điều-không-kiểm-được"></a>

## Something that cannot be controlled/regulated

- The grant checks the requested model. Kiro does not report which model actually ran.
- Legacy dispatch and v1 QC do not use this v2 list.
