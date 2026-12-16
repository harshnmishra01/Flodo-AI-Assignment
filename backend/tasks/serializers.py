from rest_framework import serializers

from .models import Task


class TaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = ["id", "title", "description", "due_date", "status", "blocked_by"]

    def validate(self, attrs):
        task = self.instance
        status = attrs.get("status", task.status if task else "To-Do")
        # PATCH may omit the dependency. Explicit null removes it.
        if "blocked_by" in attrs:
            blocker = attrs["blocked_by"]
        else:
            blocker = task.blocked_by if task else None

        if blocker:
            changed = task is None or blocker.pk != task.blocked_by_id
            if changed and blocker.status == "Done":
                raise serializers.ValidationError({"blocked_by": "Choose an unfinished task."})
            if changed:
                self.check_chain(blocker)
            if status == "Done" and blocker.status != "Done":
                raise serializers.ValidationError({"status": "Complete the blocking task first."})

        if task and task.status == "Done" and status != "Done":
            if task.blocked_tasks.filter(status="Done").exists():
                raise serializers.ValidationError({"status": "Reopen completed dependent tasks first."})
        return attrs

    def check_chain(self, blocker):
        """Follow a single parent chain without recursion, including legacy cycles."""
        seen = {self.instance.pk} if self.instance else set()
        while blocker is not None:
            if blocker.pk in seen:
                raise serializers.ValidationError({"blocked_by": "This dependency forms a cycle."})
            seen.add(blocker.pk)
            blocker = blocker.blocked_by
