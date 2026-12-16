from rest_framework.test import APITestCase

from .models import Task


class TaskAPITests(APITestCase):
    url = "/api/tasks/"
    fields = {"description": "Prepare release", "due_date": "2027-03-01"}

    def task(self, title, **kwargs):
        return Task.objects.create(title=title, **self.fields, **kwargs)

    def update(self, task, **data):
        return self.client.patch(f"{self.url}{task.pk}/", data, format="json")

    def test_create_and_edit(self):
        response = self.client.post(self.url, dict(self.fields, title="Plan"), format="json")
        self.assertEqual(response.status_code, 201)
        task = Task.objects.get(pk=response.data["data"]["id"])
        self.assertEqual(self.update(task, title="Schedule").data["data"]["title"], "Schedule")

    def test_reject_self_reference(self):
        task = self.task("A")
        self.assertEqual(self.update(task, blocked_by=task.pk).status_code, 400)
        task.refresh_from_db()
        self.assertIsNone(task.blocked_by_id)

    def test_reject_indirect_cycle(self):
        a = self.task("A")
        b = self.task("B", blocked_by=a)
        c = self.task("C", blocked_by=b)
        self.assertIn("blocked_by", self.update(a, blocked_by=c.pk).data)

    def test_reject_link_into_preexisting_cycle(self):
        a = self.task("A")
        b = self.task("B", blocked_by=a)
        Task.objects.filter(pk=a.pk).update(blocked_by=b)
        self.assertEqual(self.update(self.task("C"), blocked_by=a.pk).status_code, 400)

    def test_status_only_patch_honours_existing_blocker(self):
        child = self.task("B", blocked_by=self.task("A"))
        self.assertEqual(self.update(child, status="Done").status_code, 400)
        child.refresh_from_db()
        self.assertEqual(child.status, "To-Do")

    def test_cannot_create_completed_but_blocked_task(self):
        payload = dict(self.fields, title="B", status="Done", blocked_by=self.task("A").pk)
        self.assertEqual(self.client.post(self.url, payload, format="json").status_code, 400)

    def test_completed_task_cannot_acquire_open_blocker(self):
        task = self.task("A", status="Done")
        self.assertEqual(self.update(task, blocked_by=self.task("B").pk).status_code, 400)

    def test_assigned_blocker_may_finish_and_be_resent_by_client(self):
        a = self.task("A")
        b = self.task("B", blocked_by=a)
        self.assertEqual(self.update(a, status="Done").status_code, 200)
        payload = dict(self.fields, title="B", blocked_by=a.pk, status="Done")
        self.assertEqual(self.client.put(f"{self.url}{b.pk}/", payload, format="json").status_code, 200)
        self.assertEqual(self.update(a, status="In Progress").status_code, 400)
        self.assertEqual(self.update(b, status="To-Do").status_code, 200)
        self.assertEqual(self.update(a, status="In Progress").status_code, 200)

    def test_completed_task_cannot_be_new_blocker(self):
        a = self.task("A", status="Done")
        self.assertEqual(self.update(self.task("B"), blocked_by=a.pk).status_code, 400)

    def test_clear_dependency_and_complete(self):
        task = self.task("B", blocked_by=self.task("A"))
        self.assertEqual(self.update(task, blocked_by=None, status="Done").status_code, 200)
        task.refresh_from_db()
        self.assertIsNone(task.blocked_by_id)

    def test_delete_releases_dependents(self):
        a = self.task("A")
        b = self.task("B", blocked_by=a)
        self.assertEqual(self.client.delete(f"{self.url}{a.pk}/").status_code, 200)
        b.refresh_from_db()
        self.assertIsNone(b.blocked_by_id)

    def test_invalid_fields(self):
        task = self.task("A")
        for data in ({"due_date": "invalid"}, {"status": "Unknown"}, {"blocked_by": 99999}):
            with self.subTest(data=data):
                self.assertEqual(self.update(task, **data).status_code, 400)

    def test_filter_and_search(self):
        self.task("Review code")
        self.task("Review docs", status="Done")
        self.task("Release")
        response = self.client.get(self.url, {"status": "To-Do", "search": "review"})
        self.assertEqual([row["title"] for row in response.data], ["Review code"])
