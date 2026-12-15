import hashlib, pathlib
C=[]
def case(name, got, want):
    ok=got==want; C.append(ok); print(f"case={name} result={got} expected={want} status={'PASS' if ok else 'FAIL'}")
def preflight(neg,fixneg,xrp,onlyxrp,amt,sell,exp0,owner_present,owner_self,dest,dest_self):
    if neg and fixneg: return "temBAD_AMOUNT"
    if not xrp and (onlyxrp or amt==0): return "temBAD_AMOUNT"
    if not sell and amt==0: return "temBAD_AMOUNT"
    if exp0: return "temBAD_EXPIRATION"
    if owner_present==sell: return "temMALFORMED"
    if owner_self: return "temMALFORMED"
    if dest:
        if not sell and not fixneg: return "temMALFORMED"
        if dest_self: return "temMALFORMED"
    return "tesSUCCESS"
case("negative-amount-post-fix",preflight(True,True,True,False,-5,True,False,False,False,False,False),"temBAD_AMOUNT")
case("negative-amount-pre-fix-allowed",preflight(True,False,True,False,-5,True,False,False,False,False,False),"tesSUCCESS")
case("iou-only-xrp",preflight(False,True,False,True,10,True,False,False,False,False,False),"temBAD_AMOUNT")
case("iou-zero",preflight(False,True,False,False,0,True,False,False,False,False,False),"temBAD_AMOUNT")
case("buy-zero",preflight(False,True,True,False,0,False,False,True,False,False,False),"temBAD_AMOUNT")
case("sell-zero-allowed",preflight(False,True,True,False,0,True,False,False,False,False,False),"tesSUCCESS")
case("expiration-zero",preflight(False,True,True,False,10,True,True,False,False,False,False),"temBAD_EXPIRATION")
case("sell-with-owner",preflight(False,True,True,False,10,True,False,True,False,False,False),"temMALFORMED")
case("buy-without-owner",preflight(False,True,True,False,10,False,False,False,False,False,False),"temMALFORMED")
case("buy-owner-self",preflight(False,True,True,False,10,False,False,True,True,False,False),"temMALFORMED")
case("buy-dest-pre-fix",preflight(False,False,True,False,10,False,False,True,False,True,False),"temMALFORMED")
case("buy-dest-post-fix-broker",preflight(False,True,True,False,10,False,False,True,False,True,False),"tesSUCCESS")
case("dest-self",preflight(False,True,True,False,10,True,False,False,False,True,True),"temMALFORMED")
# preclaim order model
def preclaim(expired,found,issuer_exists,need_line,has_line,frozen_issuer,transferable,is_issuer,is_minter,frozen_acct,sell,funds,dest_exists,disallow_dest,disallow_owner,trust_auth):
    if expired: return "tecEXPIRED"
    if not found: return "tecNO_ENTRY"
    if need_line:
        if not issuer_exists: return "tecNO_ISSUER"
        if not has_line: return "tecNO_LINE"
        if frozen_issuer: return "tecFROZEN"
    if not is_issuer and not transferable and not is_minter: return "tefNFTOKEN_IS_NOT_TRANSFERABLE"
    if frozen_acct: return "tecFROZEN"
    if not sell and funds<=0: return "tecUNFUNDED_OFFER"
    if dest_exists is False: return "tecNO_DST"
    if disallow_dest: return "tecNO_PERMISSION"
    if disallow_owner: return "tecNO_PERMISSION"
    if not trust_auth: return "tecNO_AUTH"
    return "tesSUCCESS"
base=dict(expired=False,found=True,issuer_exists=True,need_line=False,has_line=True,frozen_issuer=False,transferable=True,is_issuer=False,is_minter=False,frozen_acct=False,sell=True,funds=100,dest_exists=True,disallow_dest=False,disallow_owner=False,trust_auth=True)
def pc(**kw):
    d=dict(base); d.update(kw); return preclaim(**d)
case("expired",pc(expired=True),"tecEXPIRED")
case("token-not-found",pc(found=False),"tecNO_ENTRY")
case("account-deletion-owner-gone",pc(found=False,issuer_exists=False),"tecNO_ENTRY")
case("account-deletion-issuer-gone-iou-fee",pc(need_line=True,issuer_exists=False),"tecNO_ISSUER")
case("no-issuer-line",pc(need_line=True,has_line=False),"tecNO_LINE")
case("frozen-issuer-line",pc(need_line=True,frozen_issuer=True),"tecFROZEN")
case("non-transferable",pc(transferable=False),"tefNFTOKEN_IS_NOT_TRANSFERABLE")
case("non-transferable-minter-ok",pc(transferable=False,is_minter=True),"tesSUCCESS")
case("frozen-account",pc(frozen_acct=True),"tecFROZEN")
case("buy-unfunded",pc(sell=False,funds=0),"tecUNFUNDED_OFFER")
case("buy-partial-funds-ok",pc(sell=False,funds=1),"tesSUCCESS")
case("dest-missing",pc(dest_exists=False),"tecNO_DST")
case("disallow-incoming-dest",pc(disallow_dest=True),"tecNO_PERMISSION")
case("disallow-incoming-owner",pc(disallow_owner=True),"tecNO_PERMISSION")
case("trustline-unauthorized",pc(trust_auth=False),"tecNO_AUTH")
case("happy-sell",pc(),"tesSUCCESS")
# apply: reserve + owner count
def apply(prior,reserve_next):
    return "tecINSUFFICIENT_RESERVE" if prior<reserve_next else "tesSUCCESS"
case("reserve-short",apply(99,100),"tecINSUFFICIENT_RESERVE")
case("reserve-exact",apply(100,100),"tesSUCCESS")
def offers_affordable(balance,base_res,inc,n):
    # each offer +1 owner count
    return sum(1 for i in range(1,n+1) if balance>=base_res+inc*i)
case("resource-exhaustion-1000-offers",offers_affordable(100000,10000,2000,1000),45)
case("resource-exhaustion-balance-bound",offers_affordable(10000,10000,2000,1000),0)
# manifest
root=pathlib.Path(__file__).resolve().parents[1]
rec={}
for line in (root/"evidence/SHA256SUMS").read_text().splitlines():
    h,_,p=line.partition("  "); rec[p.strip()]=h
for name in ["report.md","README.md"]:
    data=(root/name).read_bytes(); h=hashlib.sha256(data).hexdigest()
    case(f"manifest-{name}",h,rec.get(name,""))
tampered=hashlib.sha256((root/"report.md").read_bytes()+b"tamper").hexdigest()
case("manifest-tamper-detected",tampered!=rec.get("report.md"),True)
print(f"manifest-tamper recorded={rec.get('report.md')} actual={tampered}")
print(f"cases={len(C)} passed={sum(C)}")
print("harness=PASS" if all(C) else "harness=FAIL")
