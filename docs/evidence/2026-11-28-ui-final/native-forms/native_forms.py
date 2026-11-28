from harness import *
from pathlib import Path
ST=Path(__file__).resolve().parent
ctx=Context("smoke")
ctx.out=ST/"evidence"/ctx.phase/"native"
ctx.out.mkdir(exist_ok=True)
seed=ctx.sql("SELECT id,sku,stock,version FROM product WHERE sku IN ('CSU-LMK-NOTE-01','CSU-GRAD-BOX-01','CSU-CLB-STAND-01') ORDER BY id")
ids={sku:pid for pid,sku,stock,version in seed}
no_gallery=ctx.sql("SELECT p.id FROM product p WHERE p.status='ON_SALE' AND NOT EXISTS(SELECT 1 FROM product_image i WHERE i.product_id=p.id) AND p.cover_image IS NOT NULL AND p.sku='CSU-CLB-STAND-01'")
# Use an existing valid cover whose gallery is removed in this dedicated fixture if the seed has no deterministic valid-cover no-album SKU.
if not no_gallery or no_gallery[0][0]==ids["CSU-CLB-STAND-01"]:
    cover=ids["CSU-LMK-NOTE-01"]
    ctx.sql(f"DELETE FROM product_image WHERE product_id={cover}","prepare valid-cover no-album browser fixture")
else:
    cover=no_gallery[0][0]
ctx.sql("DELETE FROM cart_item WHERE user_id=1","prepare empty Alice cart in browser-only schema")
before=ctx.snapshot("browser SQL before")
node=Path("D:/nodejs/node.exe")
bundle=Path("C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1123-915-0_26.1123.915.0_x64__3k8sg7r9htsxt/dependencies/node/node_modules/playwright")
env=dict(os.environ,D5_USER=ctx.user,D5_ADMIN=ctx.admin,D5_SEED=seed_password,D5_PLAYWRIGHT=str(bundle),D5_EVIDENCE=str(ctx.out),
         D5_NOTE=ids["CSU-LMK-NOTE-01"],D5_GIFT=ids["CSU-GRAD-BOX-01"],D5_MISSING=ids["CSU-CLB-STAND-01"],D5_NOGALLERY=cover)
p=subprocess.run([str(node),str(ST/"native_forms.cjs")],env=env,timeout=125,capture_output=True,creationflags=NO_WINDOW)
if p.returncode!=0:
    print("Browser tool/client returned",p.returncode)
    sys.exit(1)
result=json.loads((ctx.out/"browser-result.json").read_bytes())
ctx.check("browser result PASS",result["overall"]=="PASS")
order=result["order"]
assert re.fullmatch(r"[A-Za-z0-9_-]{1,40}",order)
ctx.check("no-JS final completed paid/ship/receipt order exactly 85",
    ctx.sql(f"SELECT status,total_amount,payment_method,shipped_at IS NOT NULL,completed_at IS NOT NULL FROM sales_order WHERE order_no='{order}'")==[("COMPLETED","85.00","MOCK","1","1")])
ctx.check("no-JS 2 x 18 + 49 in historical lines",
    ctx.sql(f"SELECT i.sku_snapshot,i.quantity,i.unit_price,i.line_amount FROM sales_order_item i JOIN sales_order o ON i.order_id=o.id WHERE o.order_no='{order}' ORDER BY i.unit_price")==[("CSU-LMK-NOTE-01","2","18.00","36.00"),("CSU-GRAD-BOX-01","1","49.00","49.00")])
for sku,qty in [("CSU-LMK-NOTE-01",2),("CSU-GRAD-BOX-01",1)]:
    original=next(row for row in seed if row[1]==sku)
    latest=ctx.sql(f"SELECT stock,version FROM product WHERE id={original[0]}")[0]
    ctx.check("no-JS expected stock/version "+sku, latest==(str(int(original[2])-qty),str(int(original[3])+1)),
              beforeStock=original[2],afterStock=latest[0],beforeVersion=original[3],afterVersion=latest[1])
ctx.check("no-JS Alice cart cleared",ctx.sql("SELECT COUNT(*) FROM cart_item WHERE user_id=1")==[("0",)])
after=ctx.snapshot("browser SQL after")
expected={"sales_order","sales_order_item","product"}
# Empty Alice cart is restored overall; remaining rows belong to untouched users.
ctx.check("no-JS business writes changed only three expected final table digests",
          {k for k in before if before[k]!=after[k]}==expected)
write_json(ctx.out/"verification-result.json",{"result":"PASS","browserAssertions":len(result["checks"]),"crossModuleOrder":order})

