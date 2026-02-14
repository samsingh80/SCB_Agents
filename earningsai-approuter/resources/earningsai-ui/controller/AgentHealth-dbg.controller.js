sap.ui.define([
    "./BaseController",
    "sap/ui/model/json/JSONModel"
], function (BaseController, JSONModel) {
    "use strict";

    return BaseController.extend("com.earningsai.controller.AgentHealth", {

        onInit: function () {
            // Initialize with loading state
            var oViewModel = new JSONModel({
                busy: true,
                capabilities: [],
                metrics: {
                    total_tasks: 0,
                    completed_tasks: 0,
                    failed_tasks: 0,
                    success_rate: 0,
                    avg_execution_time_ms: 0
                },
                capabilities_metrics: [],
                recent_tasks: []
            });
            this.setModel(oViewModel, "agentHealth");

            // Load agent data
            this.loadAgentCapabilities();
            this.loadAgentMetrics();
        },

        loadAgentCapabilities: function () {
            var that = this;
            
            // Fetch capabilities from backend
            fetch("/api/agent-capabilities")
                .then(function (response) {
                    if (!response.ok) {
                        throw new Error("Failed to fetch capabilities");
                    }
                    return response.json();
                })
                .then(function (data) {
                    if (data.success && data.capabilities) {
                        that.getModel("agentHealth").setProperty("/capabilities", data.capabilities);
                        console.log("Loaded " + data.capabilities.length + " agent capabilities");
                    }
                })
                .catch(function (error) {
                    console.error("Error loading agent capabilities:", error);
                    that.showMessageToast("Failed to load agent capabilities");
                });
        },

        loadAgentMetrics: function () {
            var that = this;
            var oViewModel = this.getModel("agentHealth");
            
            oViewModel.setProperty("/busy", true);

            // Fetch metrics from backend
            fetch("/api/agent-health/metrics")
                .then(function (response) {
                    if (!response.ok) {
                        throw new Error("Failed to fetch metrics");
                    }
                    return response.json();
                })
                .then(function (data) {
                    if (data.success) {
                        oViewModel.setProperty("/metrics", data.metrics);
                        oViewModel.setProperty("/capabilities_metrics", data.capabilities || []);
                        oViewModel.setProperty("/recent_tasks", data.recent_tasks || []);
                        console.log("Loaded agent health metrics:", data.metrics);
                    }
                    oViewModel.setProperty("/busy", false);
                })
                .catch(function (error) {
                    console.error("Error loading agent metrics:", error);
                    that.showMessageToast("Failed to load agent metrics");
                    oViewModel.setProperty("/busy", false);
                });
        },

        onRefreshPress: function () {
            this.showMessageToast("Refreshing agent status...");
            this.loadAgentCapabilities();
            this.loadAgentMetrics();
        },

        onAgentPress: function (oEvent) {
            var oSource = oEvent.getSource();
            var oBindingContext = oSource.getBindingContext("agentHealth");
            
            if (!oBindingContext) {
                return;
            }
            
            var oCapability = oBindingContext.getObject();
            this.showMessageToast("Capability: " + oCapability.display_name);
        },

        onViewWorkflow: function (oEvent) {
            var oSource = oEvent.getSource();
            var oContext = oSource.getBindingContext("agentHealth");
            
            if (!oContext) {
                return;
            }
            
            var oTask = oContext.getObject();
            this.showMessageToast("Task: " + oTask.task_id);
        },

        onViewLogs: function (oEvent) {
            var oSource = oEvent.getSource();
            var oContext = oSource.getBindingContext("agentHealth");
            
            if (!oContext) {
                return;
            }
            
            var oTask = oContext.getObject();
            this.showMessageToast("Viewing logs for task: " + oTask.task_id);
        }
    });
});
