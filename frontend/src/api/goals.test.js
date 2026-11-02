import { describe, it, expect, vi, beforeEach } from "vitest";
import client from "./client.js";
import {
  getGoals,
  getGoal,
  createGoal,
  updateGoal,
  deleteGoal,
  linkTaskToGoal,
  unlinkTaskFromGoal,
  completeGoal,
  getGoalTasks,
} from "./goals.js";

vi.mock("./client.js", () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
    patch: vi.fn(),
    delete: vi.fn(),
  },
}));

describe("Goals API Service", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("getGoals fetches list of goals", async () => {
    client.get.mockResolvedValueOnce({
      data: [{ id: "g1", title: "Goal 1" }, { id: "g2", title: "Goal 2" }],
    });

    const result = await getGoals({ status: "ACTIVE" });
    expect(client.get).toHaveBeenCalledWith("/goals/", { params: { status: "ACTIVE" } });
    expect(result).toHaveLength(2);
  });

  it("getGoal fetches goal detail by id", async () => {
    client.get.mockResolvedValueOnce({
      data: { id: "g1", title: "Goal 1", tasks: [] },
    });

    const result = await getGoal("g1");
    expect(client.get).toHaveBeenCalledWith("/goals/g1/");
    expect(result.id).toBe("g1");
  });

  it("createGoal sends post request with payload", async () => {
    client.post.mockResolvedValueOnce({
      data: { id: "g-new", title: "New Goal", status: "ACTIVE" },
    });

    const payload = { title: "New Goal" };
    const result = await createGoal(payload);
    expect(client.post).toHaveBeenCalledWith("/goals/", payload);
    expect(result.id).toBe("g-new");
  });

  it("updateGoal patches goal by id", async () => {
    client.patch.mockResolvedValueOnce({
      data: { id: "g1", title: "Updated Goal" },
    });

    const result = await updateGoal("g1", { title: "Updated Goal" });
    expect(client.patch).toHaveBeenCalledWith("/goals/g1/", { title: "Updated Goal" });
    expect(result.title).toBe("Updated Goal");
  });

  it("deleteGoal deletes goal by id", async () => {
    client.delete.mockResolvedValueOnce({ data: {} });
    await deleteGoal("g1");
    expect(client.delete).toHaveBeenCalledWith("/goals/g1/");
  });

  it("linkTaskToGoal calls link_task endpoint", async () => {
    client.post.mockResolvedValueOnce({
      data: { id: "g1", task_count: 1 },
    });

    const result = await linkTaskToGoal("g1", "t1");
    expect(client.post).toHaveBeenCalledWith("/goals/g1/link_task/", { task_id: "t1" });
    expect(result.task_count).toBe(1);
  });

  it("unlinkTaskFromGoal calls unlink_task endpoint", async () => {
    client.post.mockResolvedValueOnce({
      data: { id: "g1", task_count: 0 },
    });

    const result = await unlinkTaskFromGoal("g1", "t1");
    expect(client.post).toHaveBeenCalledWith("/goals/g1/unlink_task/", { task_id: "t1" });
    expect(result.task_count).toBe(0);
  });

  it("completeGoal calls complete endpoint", async () => {
    client.post.mockResolvedValueOnce({
      data: { id: "g1", status: "COMPLETED" },
    });

    const result = await completeGoal("g1");
    expect(client.post).toHaveBeenCalledWith("/goals/g1/complete/");
    expect(result.status).toBe("COMPLETED");
  });

  it("getGoalTasks fetches tasks under goal", async () => {
    client.get.mockResolvedValueOnce({
      data: [{ id: "t1", title: "Task 1" }],
    });

    const result = await getGoalTasks("g1");
    expect(client.get).toHaveBeenCalledWith("/goals/g1/tasks/");
    expect(result).toHaveLength(1);
  });
});
