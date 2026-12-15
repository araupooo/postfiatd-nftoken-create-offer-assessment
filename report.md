# Postfiatd NFTokenCreateOffer Safety Assessment

Pinned upstream: postfiatorg/postfiatd `0085a1ff885d6a446369cf73a4430f75af22be55`. All file:line citations verified in a local checkout of that commit.

## Source inventory
- `src/xrpld/app/tx/detail/NFTokenCreateOffer.cpp` L29-L33 flags mask; L35-L55 preflight delegates to shared `nft::tokenOfferCreatePreflight`; L57-L82 preclaim: expired `tecEXPIRED` L59-L60, token lookup under seller (sell) or owner (buy) `tecNO_ENTRY` L66-L71, shared preclaim L73-L82; L84-L101 doApply delegates to `tokenOfferCreateApply`.
- `src/xrpld/app/tx/detail/NFTokenUtils.cpp` L837-L895 `tokenOfferCreatePreflight`: negative amount `temBAD_AMOUNT` only under fixNFTokenNegOffer L850-L852; IOU on flagOnlyXRP / zero IOU `temBAD_AMOUNT` L854-L861; buy must offer something, sell may ask zero L863-L867; expiration 0 `temBAD_EXPIRATION` L869-L870; Owner present iff buy, owner != self `temMALFORMED` L872-L878; Destination on buy offer malformed pre-fixNFTokenNegOffer (broker use piggy-backs that amendment), dest != self L880-L893.
- NFTokenUtils.cpp L897-L1021 `tokenOfferCreatePreclaim`: IOU transfer-fee line checks when no flagCreateTrustLines and xferFee nonzero — issuer gone `tecNO_ISSUER`, missing issuer line `tecNO_LINE` (featureNFTokenMintOffer exempts same-issuer), frozen `tecFROZEN` L909-L929; non-transferable unless issuer/authorized-minter `tefNFTOKEN_IS_NOT_TRANSFERABLE` L931-L941; frozen account `tecFROZEN` L943-L944; buy-offer funds must be positive (accountFunds post-fixNonFungibleTokensV1_2, accountHolds before; funds NOT reserved, may later become unfunded) `tecUNFUNDED_OFFER` L946-L968; destination must exist `tecNO_DST`, disallow-incoming `tecNO_PERMISSION` under featureDisallowIncoming L970-L986; owner disallow-incoming L988-L1002; fixEnforceNFTokenTrustlineV2 authorized-trustline check L1004-L1018.
- NFTokenUtils.cpp L1023-L1100 `tokenOfferCreateApply`: reserve for ownerCount+1 else `tecINSUFFICIENT_RESERVE` L1038-L1041; offer ID from account+sequence L1043; owner-dir + buy/sell-dir inserts, `tecDIR_FULL` L1048-L1070; offer fields incl. expiration/destination L1072-L1092; owner count +1 L1095-L1097.

## Findings
- F1 (medium): buy-offer funds are checked positive but never reserved (L946-L968 comment) — offers can silently become unfunded; accept-side must re-verify. Remediation: document; indexers should flag stale buy offers.
- F2 (medium): negative-amount and buy-destination rules are amendment-gated on fixNFTokenNegOffer (L850-L852, L880-L889) — pre-amendment history may contain negative offers / no broker destinations; consumers must gate by ledger rules.
- F3 (low): sell-for-zero is valid (L863-L867) — zero-price sell offers are gifts; UIs must warn.
- F4 (low): each offer costs one owner-count reserve step (L1038-L1041, L1095) — offer spam is reserve-bounded, modelled 45 offers on 100000 drops with 10000 base + 2000 increment.
- F5 (low): disallow-incoming and trustline-authorization checks are amendment-gated (featureDisallowIncoming, fixEnforceNFTokenTrustlineV2) — behaviour differs across amendment boundaries.

## Claim-to-evidence index
- Preflight amount/expiration/owner/destination rules: [source-derived] NFTokenCreateOffer.cpp#L35-L55, NFTokenUtils.cpp#L837-L895; cases negative-amount-post-fix, negative-amount-pre-fix-allowed, iou-only-xrp, iou-zero, buy-zero, sell-zero-allowed, expiration-zero, sell-with-owner, buy-without-owner, buy-owner-self, buy-dest-pre-fix, buy-dest-post-fix-broker, dest-self.
- Expiry and token existence: [source-derived] NFTokenCreateOffer.cpp#L57-L82; cases expired, token-not-found.
- Account deletion interaction: [source-derived] deleted owner makes token lookup fail `tecNO_ENTRY` (NFTokenCreateOffer.cpp#L66-L71); deleted NFT issuer with IOU fee returns `tecNO_ISSUER` (NFTokenUtils.cpp#L909-L913); cases account-deletion-owner-gone, account-deletion-issuer-gone-iou-fee. [unsupported] live deletion of an account holding open offers.
- Issuer fee-line and freeze gates: [source-derived] NFTokenUtils.cpp#L909-L944; cases no-issuer-line, frozen-issuer-line, frozen-account.
- Transferability: [source-derived] NFTokenUtils.cpp#L931-L941; cases non-transferable, non-transferable-minter-ok.
- Buy funds unreserved: [source-derived] NFTokenUtils.cpp#L946-L968; cases buy-unfunded, buy-partial-funds-ok.
- Destination/owner disallow-incoming: [source-derived] NFTokenUtils.cpp#L970-L1002; cases dest-missing, disallow-incoming-dest, disallow-incoming-owner.
- Trustline authorization: [source-derived] NFTokenUtils.cpp#L1004-L1018; case trustline-unauthorized.
- Reserve and owner count: [source-derived] NFTokenUtils.cpp#L1038-L1041, L1095-L1097; cases reserve-short, reserve-exact.
- Resource exhaustion: [modelled] reserve-bounded offer count; cases resource-exhaustion-1000-offers (45 affordable), resource-exhaustion-balance-bound (0). [unsupported] live directory-full (`tecDIR_FULL`) load.
- Manifest integrity: [modelled] cases manifest-report.md, manifest-README.md, manifest-tamper-detected with full SHA-256 digests.

## Reproduction
`bash run_all.sh` verifies `evidence/SHA256SUMS` before regeneration, runs `harness/nftcreateoffer.py`, prints `harness=PASS`, regenerates and re-verifies the manifest. CI runs the same plus a tamper-abort job.
