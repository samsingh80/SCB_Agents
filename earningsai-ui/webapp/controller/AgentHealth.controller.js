sap.ui.define([
    "./BaseController"
], function (BaseController) {
    "use strict";

    return BaseController.extend("com.earningsai.controller.AgentHealth", {

        onInit: function () {
            // Initialization if needed
        },

        onRefreshPress: function () {
            this.showMessageToast("Agent status refreshed");
            // In future, reload agent status from backend
        },

        onAgentPress: function (oEvent) {
            var oSource = oEvent.getSource();
            var oBindingContext = oSource.getBindingContext("app");
            var oAgent = oBindingContext.getObject();

            this.showMessageToast("Agent details for: " + oAgent.name);
            // In future, show agent detail dialog or navigate to detail page
        },

        onViewWorkflow: function (oEvent) {
            var oSource = oEvent.getSource();
            var oContext = oSource.getBindingContext("app");
            var oWorkflow = oContext.getObject();

            this.showMessageToast("Viewing workflow: " + oWorkflow.id);
            // In future, show workflow execution detail dialog
        },

        onViewLogs: function (oEvent) {
            var oSource = oEvent.getSource();
            var oContext = oSource.getBindingContext("app");
            var oWorkflow = oContext.getObject();

            this.showMessageToast("Viewing logs for: " + oWorkflow.id);
            // In future, show logs dialog or navigate to log viewer
        }
    });
});
