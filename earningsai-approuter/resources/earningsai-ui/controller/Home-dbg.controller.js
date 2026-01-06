sap.ui.define([
    "./BaseController",
    "sap/m/MessageBox"
], function (BaseController, MessageBox) {
    "use strict";

    return BaseController.extend("com.earningsai.controller.Home", {

        onInit: function () {
            // Load documents to update count
            this.loadDocuments();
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
        }
    });
});
