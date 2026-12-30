import sys,json,uuid,pathlib
root=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'applications'))
import server
folder=root/'workflows'
folder.mkdir(exist_ok=True)
def uid(key):return str(uuid.uuid5(uuid.NAMESPACE_URL,'local-ai/'+key))
def node(kind,name,v,p,x,y=0):
    return dict(id=uid(task+name),name=name,type='n8n-nodes-base.'+kind,typeVersion=v,parameters=p,position=[x,y])
def edge():return dict(main=[[dict(node='Execute',type='main',index=0)]])
cred=dict(httpHeaderAuth=dict(id='LocalEngineKey01',name='Local Engine'))
for task in sorted(server.allowed):
    w=node('webhook','Receive',2,dict(httpMethod='POST',path='local-'+task,authentication='headerAuth',responseMode='lastNode',responseData='firstEntryJson',options={}),0)
    w.update(webhookId=uid(task),credentials=cred)
    h=node('httpRequest','Execute',4.2,dict(method='POST',url='http://api:8787/engine/'+task,authentication='genericCredentialType',genericAuthType='httpHeaderAuth',sendBody=True,specifyBody='json',jsonBody='={{ JSON.stringify($json.body || {}) }}',options=dict(timeout=310000)),300)
    h.update(credentials=cred)
    nodes=[w,h]
    connections={'Receive':edge()}
    if task=='health':
        nodes.append(node('scheduleTrigger','Every five minutes',1.2,dict(rule=dict(interval=[dict(field='minutes',minutesInterval=5)])),0,220))
        connections['Every five minutes']=edge()
    data=dict(id=uid(task).replace('-','')[:16],versionId=uid(task+'version'),name='Local AI / '+task,active=False,nodes=nodes,connections=connections,settings=dict(executionOrder='v1',timezone='America/Chicago'))
    (folder/(task+'.json')).write_text(json.dumps(data,indent=2),encoding='utf8')
