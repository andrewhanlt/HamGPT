param([switch]$Apply)
. "$PSScriptRoot\common.ps1"
if($env:DOCKER_HOST -or (docker context inspect --format '{{.Endpoints.docker.Host}}') -notlike 'npipe:*'){throw 'Use local Docker Desktop'}
if($Apply){
 if(!(Test-Path private/images.yaml)){throw 'Missing image lock. Check the project folder.'}
 Invoke-Stack config --quiet
 Invoke-Stack up -d --no-deps --build --pull never api web
 Wait-Endpoint http://127.0.0.1:8787/
 Wait-Endpoint http://127.0.0.1:3000/health
}
$probe=@'
import os,json,urllib.request,urllib.parse,urllib.error
print('Configured result cap:',os.getenv('WEB_SEARCH_RESULT_COUNT','unset'))
if os.getenv('WEB_SEARCH_ENGINE'):
    print('Concurrent search requests:',os.getenv('WEB_SEARCH_CONCURRENT_REQUESTS','unset'))
def probe(label,url):
    try:
        with urllib.request.urlopen(url,timeout=32) as response:
            obj=json.load(response)
        results=obj.get('results',[])
        print(label,'results:',len(results),flush=True)
        official=0
        for r in results[:8]:
            host=urllib.parse.urlsplit(r.get('url') or '').hostname or ''
            snippet=(r.get('content') or '').strip()
            title=(r.get('title') or '').strip()
            if (host=='nvidia.com' or host.endswith('.nvidia.com')) and snippet and 'geforce' in (title+' '+snippet).lower():
                official+=1
            print(' ',ascii(host),ascii(title[:85]),'snippet characters:',len(snippet))
        print('NVIDIA GeForce links with snippets:',official,flush=True)
    except urllib.error.HTTPError as e:
        print(label,'HTTP',e.code)
    except Exception as e:
        print(label,type(e).__name__)
q='site:nvidia.com GeForce RTX 50 Series announcement'
params=urllib.parse.urlencode(dict(q=q,format='json'))
if os.getenv('WEB_SEARCH_ENGINE'):
    print('Provider:',os.getenv('WEB_SEARCH_ENGINE'),'snippets only in legacy mode:',os.getenv('BYPASS_WEB_SEARCH_WEB_LOADER'))
    url=os.getenv('SEARXNG_QUERY_URL','')
    if url.split('?')[0]!='http://api:8790/search':
        print('Unexpected search endpoint. Check WebUI settings.')
    else:
        probe('Web container to adapter',url.split('?')[0]+'?'+params)
else:
    for group in ('default','bing,brave,duckduckgo,wikipedia'):
        suffix='' if group=='default' else '&engines='+group
        probe('SearXNG '+group,'http://search:8080/search?'+params+suffix)
'@
foreach($service in 'web','api'){
 Write-Host "Testing from $service"
 $probe | docker compose --env-file private/live.env -f compose/compose.yaml exec -T $service python -
 Require-Success
}
