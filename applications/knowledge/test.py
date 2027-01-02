import tempfile,os,json,secrets
from pathlib import Path
from fastapi.testclient import TestClient
from pypdf import PdfWriter
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    keys={r:secrets.token_hex(32) for r in ("Engineering","Academic","Finance","General")}
    (root/"keys").write_text(json.dumps(keys))
    os.environ.update(VAULT=tmp,STATE=tmp,KEYFILE=str(root/"keys"))
    import api
    for r in keys:(root/r).mkdir()
    c=TestClient(api.app)
    def use(r):c.headers["Authorization"]="Bearer "+keys[r]
    assert c.get("/academic/list").status_code==401
    for role in keys:
        use(role)
        spec=c.get("/"+role.lower()+"/openapi.json").json()
        print(role,spec["servers"],list(spec["paths"]))
        if role!="General":
            path="/"+role.lower()+"/create"
            data=dict(title="Lab",markdown="Exam due 2027-01-10")
            assert c.post(path,json=data).is_success
            assert c.post(path,json=data).status_code==409
            assert c.post(path,json=dict(title="../bad",markdown="bad")).status_code==422
    assert len(c.get("/general/list").json())==3
    assert c.post("/general/create",json=data).status_code==404
    use("Academic")
    assert c.get("/finance/list").status_code==401
    for n in ["Finance/Lab.md","Academic/../Finance/Lab.md"]:
        assert c.get("/academic/read",params=dict(path=n)).status_code==404
    pdf=PdfWriter()
    pdf.add_blank_page(width=300,height=300)
    pdf.write(str(root/"Academic"/"book.pdf"))
    api.embed=lambda *args:[]
    api.index()
    assert c.get("/academic/deadlines").json()
    assert c.get("/academic/search?query=Exam").json()["hits"][0]["path"]=="Academic/Lab.md"
    assert "PDF page 1" in c.get("/academic/read?path=Academic/book.pdf").json()["text"]
    edit=dict(path="Academic/Lab.md",markdown="Changed")
    assert c.post("/academic/proposal",json=edit).is_success
    assert c.post("/academic/append",json=edit).is_success
    assert next((root/"history"/edit["path"]).iterdir()).read_text()==data["markdown"]
    api.embed=lambda texts,*args:[[1.,0.] for _ in texts]
    api.index()
    assert c.get("/academic/search?query=Changed").json()["mode"]=="hybrid"
    (root/"Academic"/"Lab.md").unlink()
    api.scan()
    assert not api.DB.execute("select path from docs where path='Academic/Lab.md'").fetchall()
    api.DB.close()
    print("PASS")
