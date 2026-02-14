class CreateOrganizations(web.RequestHandler):
    interval = 1
    executor = ThreadPoolExecutor(10)

    def prepare(self):
        permission = check_permission(self.request)
        if not permission[0]:
            self.write(json.dumps({"status": 209, "message": permission[1]}))
            self.finish()

    @run_on_executor
    def post(self):
        # todo: 创建组织


class GetOrganizationsList(web.RequestHandler):
    interval = 1
    executor = ThreadPoolExecutor(10)

    def prepare(self):
        permission = check_permission(self.request)
        if not permission[0]:
            self.write(json.dumps({"status": 209, "message": permission[1]}))
            self.finish()

    @run_on_executor
    def post(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.1")
        try:
            data = json.loads(self.request.body)
            generate_logs(data, api_name="GetOrganizationsList")
            res_json = Users().get_organizations_list(data)
            self.write(res_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            res_json = json.dumps(
                {"status": 202, "data": None, "message": "获取组织列表失败"}
            )
            self.write(res_json)


class UpdateOrganizationsStatus(web.RequestHandler):
    interval = 1
    executor = ThreadPoolExecutor(10)

    def prepare(self):
        permission = check_permission(self.request)
        if not permission[0]:
            self.write(json.dumps({"status": 209, "message": permission[1]}))
            self.finish()

    @run_on_executor
    def post(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.1")
        try:
            data = json.loads(self.request.body)
            generate_logs(data, api_name="UpdateOrganizationsStatus")
            res_json = Users().update_organizations_status(data)
            self.write(res_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            res_json = json.dumps(
                {"status": 202, "data": None, "message": "获取组织列表失败"}
            )
            self.write(res_json)



class GetOrgAuthorizationCode(web.RequestHandler):
    interval = 1
    executor = ThreadPoolExecutor(10)

    def prepare(self):
        permission = check_permission(self.request)
        if not permission[0]:
            self.write(json.dumps({"status": 209, "message": permission[1]}))
            self.finish()

    @run_on_executor
    def post(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.1")
        try:
            data = json.loads(self.request.body)
            generate_logs(data, api_name="GetOrgAuthorizationCode")
            res_json = Users().get_org_authorization_code(data)
            self.write(res_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            res_json = json.dumps(
                {"status": 202, "data": None, "message": "获取组织授权码失败"}
            )
            self.write(res_json)