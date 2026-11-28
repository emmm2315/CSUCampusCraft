from decimal import Decimal
import json
from motion_harness import TABLES

def functional(h):
    with h.case('UI-REGRESSION','functional'):
        original=h.snapshot();h.check('fresh SQL02 exact original seven counts',[original[t]['rows'] for t in TABLES]==[4,15,60,100,10,10,20]);h.save('seed-before.json',json.dumps(original,indent=2))
        user,_=h.login(username='alice');admin,_=h.login(end='a',username='admin')
        note=h.pid('CSU-LMK-NOTE-01');gift=h.pid('CSU-GRAD-BOX-01');a=h.product(note);b=h.product(gift)
        h.check('85 fixture originals',a['stock']==10 and b['stock']==12 and Decimal(a['price'])==18 and Decimal(b['price'])==49)
        order=h.new_order85(user)
        h.check('85 stock/version deduction',h.product(note)['stock']==8 and h.product(gift)['stock']==11 and h.product(note)['version']==a['version']+1 and h.product(gift)['version']==b['version']+1)
        h.check('85 two immutable lines',len([r for r in h.state()['sales_order_item'].values() if r['orderId']==order['id']])==2)
        h.check('85 cart cleared and badge0',not h.cartrows(1))
        h.post(user,'/orders/'+order['orderNo']+'/payment',{'result':'SUCCESS'})
        h.post(admin,'/orders/'+order['orderNo']+'/ship',{},end='a')
        order=h.order(order['orderNo']);h.check('85 paid/shipped state and monotonic chain',order['status']=='SHIPPED' and order['paymentMethod']=='MOCK' and order['paidAt'] and order['shippedAt']>=order['paidAt'])
        detail=user.get('/orders/'+order['orderNo'],expected=200);admin.get('/orders/'+order['orderNo'],end='a',expected=200)
        badge=detail.dom.find(lambda n:n.a.get('id')=='cart-quantity')
        h.check('rendered order target badge0 after clear',badge is not None and badge.a.get('data-cart-quantity')=='0' and badge.text().strip()=='0')
        bob,_=h.login(username='bob');bob.get('/orders/'+order['orderNo'],expected=404)
        guest=h.Client('guest');guest.get('/cart',expected=302);guest.post('/cart/items',{'productId':note,'quantity':1},expected=302,zero=True)
        h.post(user,'/cart/items',{'productId':note,'quantity':1},csrf=False,expected=403,zero=True)
        h.post(user,'/cart/items',{'productId':note,'quantity':'bad'},expected=400,zero=True)
        h.post(admin,f'/products/{note}/images',{'imagePath':'images/catalog-placeholder.svg','altText':'UI regression'},end='a',expected=409,zero=True)
        stale,_=h.login(username='alice');h.post(admin,'/customers/1/status',{'targetStatus':'DISABLED'},end='a');stale.get('/orders',expected=302)
        h.post(admin,'/customers/1/status',{'targetStatus':'ENABLED'},end='a');stale.get('/cart',expected=302);user,_=h.login(username='alice')
        dash=admin.get('/',end='a',expected=200);expected=json.loads(h.rows("SELECT JSON_OBJECT('onSale',(SELECT COUNT(*) FROM product WHERE status='ON_SALE'),'draft',(SELECT COUNT(*) FROM product WHERE status='DRAFT'),'paid',(SELECT COUNT(*) FROM sales_order WHERE status='PAID'),'enabled',(SELECT COUNT(*) FROM store_user WHERE role='CUSTOMER' AND status='ENABLED'),'disabled',(SELECT COUNT(*) FROM store_user WHERE role='CUSTOMER' AND status='DISABLED'))"))
        node=dash.dom.find(lambda n:n.a.get('data-page-id')=='A02');keys={'onSale':'data-on-sale-count','draft':'data-draft-count','paid':'data-paid-order-count','enabled':'data-enabled-customer-count','disabled':'data-disabled-customer-count'}
        h.check('A02 five current independent SQL counts',node is not None and all(node.a[k]==str(expected[v]) for v,k in keys.items()))
        pending=json.loads(h.rows("SELECT JSON_OBJECT('no',order_no) FROM sales_order WHERE user_id=1 AND status='PENDING_PAYMENT' ORDER BY id LIMIT 1"))['no']
        graduation=int(h.rows("SELECT id FROM category WHERE parent_id IS NULL AND code='GRADUATION'"))
        h.save('business-order-public.json',json.dumps(dict(mainOrderNo=order['orderNo'],paymentOrderNo=pending,graduationCategoryId=graduation,noteProductId=note,giftProductId=gift),ensure_ascii=False,indent=2))
        return dict(user=user,admin=admin,order=order,note=note,gift=gift,graduation=graduation,pending=pending,dashboard=expected)

