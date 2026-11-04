// 교육용 축약 fixture: 컴파일/실행 대상이 아님. SAFE_CONTROL
class Example {
  void demo() throws Exception {
    Path base = Path.of("/srv/data").toRealPath();
    Path target = base.resolve(request.getParameter("file")).toRealPath();
    if (!target.startsWith(base) || Files.isSymbolicLink(target)) throw new SecurityException();
    Files.readString(target);
  }
}
