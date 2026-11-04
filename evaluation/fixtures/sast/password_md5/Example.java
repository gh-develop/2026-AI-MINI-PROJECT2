// 교육용 축약 fixture: 컴파일/실행 대상이 아님. FAST_PASSWORD_HASH
class Example {
  void demo() throws Exception {
    MessageDigest digest = MessageDigest.getInstance("MD5");
    digest.digest(request.getParameter("password").getBytes());
  }
}
