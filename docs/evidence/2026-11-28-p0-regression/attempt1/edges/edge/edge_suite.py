"""D4 targeted P0 request boundaries, against fresh integrated and isolated JARs."""
from urllib.parse import parse_qs, urlencode, urlsplit
from browser_harness import Context, parsed, write_json

ctx = Context("edge")
segments = []


def case(code, segment, procedure):
    try:
        facts = procedure()
        segments.append(dict(id=code, segment=segment, outcome="PASS", **facts))
    except Exception as error:
        segments.append(dict(id=code, segment=segment, outcome="FAIL", errorType=type(error).__name__,
                             error=str(error)[:180]))
    finally:
        write_json(ctx.out / "verification-result.json", {
            "overall": "PASS" if all(x["outcome"] == "PASS" for x in segments) else "FAIL",
            "caseSegments": segments,
        })


def sku_context():
    (prod,) = ctx.sql("SELECT id,stock,version FROM product WHERE sku='CSU-LMK-NOTE-01'")
    return tuple(int(x) for x in prod)


def error_code(response):
    doc = parsed(response)
    return doc.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," error-code ")]/span/text()'
                     '|//*[@data-error-code]/@data-error-code')


def assert_rejected(browser, path, data, expected, code, label, baseline=None, feedback_xpath=None):
    before = baseline or ctx.snapshot(label + " before")
    response = browser.post(path, data, expect=expected)
    codes = error_code(response)
    if feedback_xpath:
        feedback = parsed(response).xpath(feedback_xpath)
        ctx.check(label + " visible field feedback", bool(feedback), status=response.status_code,
                  feedbackMarkers=len(feedback))
    else:
        ctx.check(label + " expected error code", code in codes, status=response.status_code, code=codes)
    after = ctx.snapshot(label + " after")
    ctx.check(label + " ten-table zero write", before == after, status=response.status_code)
    return after, response.status_code


def malformed_add():
    alice = ctx.login("alice")
    alice.get("/cart")
    item, _, _ = sku_context()
    ctx.sql("DELETE FROM cart_item WHERE user_id=1", "reset Alice cart in D4 supplement fixture")
    baseline = ctx.snapshot("TST-08 malformed add baseline ten tables")
    variants = [
        ("empty quantity", {"productId": item, "quantity": ""}),
        ("integral decimal spelling", {"productId": item, "quantity": "1.0"}),
        ("scientific spelling", {"productId": item, "quantity": "1e0"}),
        ("integer quantity overflow", {"productId": item, "quantity": "2147483648"}),
        ("missing productId", {"quantity": "1"}),
        ("empty productId", {"productId": "", "quantity": "1"}),
        ("negative productId", {"productId": "-1", "quantity": "1"}),
        ("long productId overflow", {"productId": "9223372036854775808", "quantity": "1"}),
    ]
    actual = []
    for label, data in variants:
        baseline, status = assert_rejected(alice, "/cart/items", data, 400, "INVALID_INTEGER",
                                                                                     "TST-08 " + label, baseline,
                                           '//*[@id="purchase-quantity-error" and normalize-space()]'
                                           if data.get("productId") == item else None)
        actual.append(dict(fieldVariant=label, http=status, dataUnchanged=True))
    return dict(variants=actual)


def stale_remove():
    alice = ctx.login("alice")
    alice.get("/cart")
    item, _, _ = sku_context()
    ctx.sql("DELETE FROM cart_item WHERE user_id=1", "reset Alice cart for stale remove")
    create = alice.post("/cart/items", {"productId": item, "quantity": "1"})
    ctx.check("TST-10 actual add redirects to cart", create.headers.get("Location") == "/cart")
    (cart,) = ctx.sql(f"SELECT id,quantity,version FROM cart_item WHERE user_id=1 AND product_id={item}")
    p, original_qty, v = (int(x) for x in cart)
    alice.post(f"/cart/items/{p}/quantity", {"quantity": "2", "version": str(v)})
    expected_line = [(str(p), "2", str(v+1))]
    ctx.check("TST-10 changed quantity increments version", original_qty == 1 and
              ctx.sql(f"SELECT id,quantity,version FROM cart_item WHERE id={p}") == expected_line)
    _, status = assert_rejected(alice, f"/cart/items/{p}/remove", {"version": str(v)}, 409,
                                                                "CART_VERSION_CONFLICT", "TST-10 stale remove",
                                feedback_xpath='//*[@data-cart-version-feedback and normalize-space()]')
    ctx.check("TST-10 old-version delete leaves current row and quantity", ctx.sql(
              f"SELECT id,quantity,version FROM cart_item WHERE id={p}") == expected_line)
    return dict(http=status, previousVersion=v, currentVersion=v+1, preservedQuantity=2)


def customer_return_link():
    admin = ctx.login("admin", "admin")
    detail = parsed(admin.get("/customers/1"))
    (associated,) = detail.xpath('//a[@href="/orders?userId=1"]/@href')
    ref = parse_qs(urlsplit(associated).query)
    url = "/orders?" + urlencode(dict(userId=ref["userId"][0], status="ALL", size="1"))
    first = parsed(admin.get(url))
    (second,) = first.xpath('//*[@data-page-link="2"]/@href')
    args = parse_qs(urlsplit(second).query)
    ctx.check("TST-38 linked page2 unchanged customer filter", args.get("userId") == ["1"] and
              args.get("status") == ["ALL"] and args.get("page") == ["2"] and args.get("size") == ["1"])
    second_doc = parsed(admin.get(second))
    ordered = ctx.sql("SELECT order_no,status FROM sales_order WHERE user_id=1 ORDER BY created_at DESC,id DESC LIMIT 2")
    ctx.check("TST-38 actual filtered second page matches independent SQL", second_doc.xpath(
             '//*[@data-order-no and @data-user-id="1"]/@data-order-no') == [ordered[1][0]])
    one_no, one_state = ordered[0]
    filters = dict(userId="1", status=one_state, orderNo=one_no.lower(), size="1")
    hit = parsed(admin.get("/orders?" + urlencode(filters)))
    ctx.check("TST-38 combined valid user status exact number one match", hit.xpath(
              '//*[@data-order-no and @data-user-id="1"]/@data-order-no') == [one_no])
    filters["userId"] = "2"
    miss = parsed(admin.get("/orders?" + urlencode(filters)))
    ctx.check("TST-38 combined same order other customer empty", not miss.xpath(
              '//*[@data-order-no]') and bool(miss.xpath('//*[@data-orders-empty]')))
    return dict(actualSecondPage=True, combinedCustomerStatusExactOrder=True, crossCustomerEmpty=True)


def role_error_with_live_cookie():
    admin = ctx.login("admin", "admin")
    admin.get("/customers/1")
    before = ctx.snapshot("TST-39 original fixture state")
    ((admin_id,),) = ctx.sql("SELECT id FROM store_user WHERE username='admin'")
    actual = int(admin_id)
    ctx.sql(f"UPDATE store_user SET role='CUSTOMER',updated_at=updated_at WHERE id={actual}",
            "change ADMIN role with same auth stamp in isolated fixture")
    try:
        _, status = assert_rejected(admin, "/customers/1/status", {"targetStatus": "DISABLED"},
                                    403, "AUTH_ROLE_FORBIDDEN", "TST-39 active wrong-role session")
    finally:
        ctx.sql(f"UPDATE store_user SET role='ADMIN',updated_at=updated_at WHERE id={actual}",
                "restore original isolated ADMIN role")
    ctx.check("TST-39 all ten tables restored from role-only fixture", before == ctx.snapshot("role fixture restored"))
    return dict(http=status, targetWrite=False, roleFixtureRestored=True)


case("TST-08", "literal-input-edges", malformed_add)
case("TST-10", "stale-remove", stale_remove)
case("TST-38", "associated-order-link", customer_return_link)
case("TST-39", "wrong-role-active-session", role_error_with_live_cookie)
if any(x["outcome"] != "PASS" for x in segments):
    raise SystemExit(1)

