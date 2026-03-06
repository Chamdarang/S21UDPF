import json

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

        return JsonResponse({'results':res},json_dumps_params={'ensure_ascii': False})
    return JsonResponse({'error':'method'},status=400)


def web_explorer(request):
    path = request.GET.get('path', '')
    s3 = S3Manager()

    try:
        # S3에서 현재 경로의 폴더와 파일 목록을 가져옴
        data = s3.get_all_contents(prefix=path)

        return JsonResponse({
            "status": "success",
            "current_path": path,
            "directories": data['folders'],  # 폴더 목록 (탐색용)
            "files": data['files'],  # 프리사인 URL이 적용된 파일 목록
        })
    except Exception as e:
        return JsonResponse({"status": "error", "message": str(e)}, status=500)

def mobile_explorer(req):
    # 1. path가 없으면 빈 문자열("")로 기본값 설정
    path = req.GET.get('path', '')

    # 만약 None이 들어오면 빈 문자열로 강제 변환 (안전장치)
    if path is None:
        path = ''

    s3 = S3Manager()
    data = s3.get_all_contents(prefix=path)

    # 2. parent_path 계산 로직 수정
    # 루트('')이거나 'Seoul/' 처럼 최상위 폴더인 경우 부모는 루트('')가 되어야 함
    if not path or path == '':
        parent_path = ""
    else:
        # 경로 끝의 '/'를 제거하고 분리 (예: "Seoul/2205광화문/" -> ["Seoul", "2205광화문"])
        parts = path.strip("/").split("/")
        if len(parts) <= 1:
            parent_path = ""
        else:
            # 마지막 요소 제외하고 다시 합침 (예: ["Seoul"] -> "Seoul/")
            parent_path = "/".join(parts[:-1]) + "/"

    return JsonResponse({
        "current_path": path,
        "parent_path": parent_path,
        "directories": [
            # 폴더 이름 추출 시 끝의 '/'를 떼고 마지막 이름을 가져옴
            {"name": d.strip("/").split("/")[-1], "path": d} for d in data.get('folders', [])
        ],
        "photos": data.get("files", []),
        "count": len(data.get("files", []))
    },json_dumps_params={'ensure_ascii': False})


def mobile_explorer_all(request):
    # ?path=Seoul/ 라고 보내면 Seoul 하위의 모든 사진을 가져옴
    path = request.GET.get('path', '')
    s3 = S3Manager()

    try:
        all_photos = s3.get_recursive_photos(prefix=path)
        return JsonResponse({
            "status": "success",
            "path": path,
            "count": len(all_photos),
            "photos": all_photos
        },json_dumps_params={'ensure_ascii': False})
    except Exception as e:
        return JsonResponse({"status": "error", "message": str(e)}, status=500)

@csrf_exempt
def api_delete_file(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        file_key = data.get('key')

        s3 = S3Manager()
        try:
            # S3에서 파일 삭제
            s3.s3.delete_object(Bucket=s3.bucket, Key=file_key)
            return JsonResponse({"status": "success"})
        except Exception as e:
            return JsonResponse({"status": "error", "message": str(e)}, status=500)