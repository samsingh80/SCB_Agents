sap.ui.define([
    "./BaseController",
    "sap/m/MessageBox",
    "sap/m/MessageToast"
], function (BaseController, MessageBox, MessageToast) {
    "use strict";

    return BaseController.extend("com.earningsai.controller.Home", {

        onInit: function () {
            // Load documents to update count
            this.loadDocuments();
            // Load dashboard statistics
            this.loadDashboardStats();
        },

        loadDashboardStats: function () {
            var that = this;

            // Fetch dashboard stats from backend
            fetch("/api/dashboard/stats", {
                method: "GET",
                headers: {
                    "Content-Type": "application/json"
                },
                credentials: "include"
            })
            .then(function (response) {
                if (!response.ok) {
                    throw new Error("Failed to load dashboard stats");
                }
                return response.json();
            })
            .then(function (data) {
                if (data.success && data.stats) {
                    // Update app model with real dashboard stats
                    var oAppModel = that.getModel("app");
                    if (oAppModel) {
                        // Update dashboard stats in model
                        oAppModel.setProperty("/dashboardStats", {
                            totalTasks: data.stats.total_tasks || 0,
                            tasksToday: data.stats.tasks_today || 0,
                            activeSessions: data.stats.active_sessions || 0,
                            totalDocuments: data.stats.total_documents || 0,
                            activeAgents: data.stats.active_agents || 0
                        });
                        console.log("Loaded dashboard stats:", data.stats);
                    }
                }
            })
            .catch(function (error) {
                console.error("Failed to load dashboard stats:", error);
                // Use fallback values on error
                var oAppModel = that.getModel("app");
                if (oAppModel) {
                    oAppModel.setProperty("/dashboardStats", {
                        totalTasks: 0,
                        tasksToday: 0,
                        activeSessions: 0,
                        totalDocuments: 0,
                        activeAgents: 0
                    });
                }
            });
        },

        loadDocuments: function () {
            var that = this;

            // Get API base URL - use relative path
            var sUrl = "/api/documents";

            // Call backend API to get documents
            fetch(sUrl, {
                method: "GET",
                headers: {
                    "Content-Type": "application/json"
                },
                credentials: "include"
            })
            .then(function (response) {
                if (!response.ok) {
                    throw new Error("Failed to load documents");
                }
                return response.json();
            })
            .then(function (data) {
                if (data.success && data.documents) {
                    // Transform backend data to UI format
                    var aDocuments = data.documents.map(function (doc) {
                        return {
                            id: doc.doc_id,
                            name: doc.filename,
                            file_type: doc.file_type,
                            status: doc.status,
                            upload_date: doc.upload_date
                        };
                    });

                    // Update app model if it exists
                    var oAppModel = that.getModel("app");
                    if (oAppModel) {
                        oAppModel.setProperty("/documents", aDocuments);
                    }
                }
            })
            .catch(function (error) {
                // Silently fail on home page
                console.error("Failed to load documents:", error);
            });
        },

        onMenuPress: function () {
            this.showMessageToast("Menu functionality - to be implemented");
        },

        onNotificationsPress: function () {
            this.showMessageToast("Notifications - to be implemented");
        },

        onUserPress: function () {
            this.showMessageToast("User profile - to be implemented");
        },

        onJoulePress: function () {
            // Joule AI Assistant integration
            MessageToast.show("Opening Joule AI Assistant...", {
                duration: 2000
            });
            
            // Open Joule in a new window
            // Note: Replace with actual Joule URL from SAP BTP when available
            var jouleUrl = "https://help.sap.com/docs/joule";
            window.open(jouleUrl, "_blank", "width=400,height=600");
            
            console.log("Joule AI Assistant opened");
        },

        onNavigateToChat: function () {
            this.getRouter().navTo("RouteChat");
        },

        onNavigateToUpload: function () {
            // For now, navigate to chat where upload functionality will be
            this.getRouter().navTo("RouteChat");
            this.showMessageToast("Use the attach button in chat to upload documents");
        },

        onNavigateToDocuments: function () {
            this.getRouter().navTo("RouteDocuments");
        },

        onNavigateToAgents: function () {
            this.getRouter().navTo("RouteAgents");
        },

        onNavigateToAgentDirectory: function () {
            this.getRouter().navTo("RouteAgentDirectory");
        }
    });
});
