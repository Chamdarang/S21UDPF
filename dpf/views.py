from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt

from dpf.utils import S3Manager


# Create your views here.

def upload_page(req):
    return render(req,'upload.html')
def gallery_list(req):
    path = req.GET.get('path','')
    s3 = S3Manager()
    data = s3.get_all_contents(prefix=path)

    return JsonResponse(data)

@csrf_exempt
def multi_upload(req):
    if req.method=='POST':
        files = req.FILES.getlist('files')
        target_folder = req.POST.get('folder').strip('/')
        s3 = S3Manager()
        res=[]

        for f in files:
            target_path = f"{target_folder}/{f.name}" if target_folder else f.name
            print(target_path)
            try:
                url = s3.upload_with_resizing(f,target_path)
                res.append({'name':f.name,'status':'success','url':url})
            except Exception as e:
                res.append({'name':f.name,'status':'fail','reason':str(e)})

        return JsonResponse({'results':res})
    return JsonResponse({'error':'method'},status=400)


def mobile_explorer(req):
    path=req.GET.get('path')
    s3 = S3Manager()
    data=s3.get_all_contents(prefix=path)

    parent_path="/".join(path.strip("/".split("/")[:-1]))
    if parent_path:
        parent_path+="/"

    return JsonResponse({
        "current_path":path,
        "parent_path":parent_path,
        "directories": [
            {"name":d.split("/")[-2],"path":d} for d in data['folders']
        ],
        "photos":data["files"],
        "count": len(data["files"])
    })