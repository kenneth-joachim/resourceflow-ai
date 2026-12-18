
import streamlit as st
import pandas as pd

from datetime import datetime
from zoneinfo import ZoneInfo

from database import (
    create_tables,
    get_inventory,
    add_inventory,
    get_item_catalogue,
    add_catalogue_item,
    update_catalogue_item,
    set_catalogue_item_active,
    get_requests,
    add_request,
    get_request_analysis,
    get_allocation_plan,
    approve_request,
    deny_request,
    get_allocations
)

from ai_engine import ask_resourceflow_ai


# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="ResourceFlow AI",
    page_icon="📦",
    layout="wide"
)

create_tables()


# =========================================================
# HELPER FUNCTIONS
# =========================================================

def rows_to_dataframe(records):
    if not records:
        return pd.DataFrame()

    return pd.DataFrame([dict(record) for record in records])


def format_number(value):
    return f"{int(value):,}"


def format_timestamp(value):
    """
    Convert stored UTC timestamps to Africa/Lagos time.
    Legacy records without timestamps show Not recorded.
    """

    if not value:
        return "Not recorded"

    try:
        timestamp = datetime.fromisoformat(value)

        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(
                tzinfo=ZoneInfo("UTC")
            )

        local_timestamp = timestamp.astimezone(
            ZoneInfo("Africa/Lagos")
        )

        return local_timestamp.strftime("%d %b %Y, %I:%M %p")

    except (ValueError, TypeError):
        return "Not recorded"


def format_duration(hours):
    if pd.isna(hours) or hours is None:
        return "Not recorded"

    total_minutes = max(int(round(float(hours) * 60)), 0)

    days, remainder = divmod(total_minutes, 1440)
    hours, minutes = divmod(remainder, 60)

    parts = []

    if days:
        parts.append(f"{days}d")

    if hours:
        parts.append(f"{hours}h")

    if minutes or not parts:
        parts.append(f"{minutes}m")

    return " ".join(parts)


# =========================================================
# APPLICATION HEADER
# =========================================================

st.title("📦 ResourceFlow AI")

st.markdown(
    """
    **Humanitarian Resource Management and Allocation Platform**

    Manage inventory, monitor community requests, analyse resource
    availability and support allocation decisions with AI.
    """
)

st.divider()


# =========================================================
# LOAD DATABASE INFORMATION
# =========================================================

inventory_records = get_inventory()
catalogue_records = get_item_catalogue(include_inactive=True)
request_records = get_requests()
allocation_records = get_allocations()

inventory_df = rows_to_dataframe(inventory_records)
catalogue_df = rows_to_dataframe(catalogue_records)
requests_df = rows_to_dataframe(request_records)
allocations_df = rows_to_dataframe(allocation_records)


# =========================================================
# DASHBOARD METRICS
# =========================================================

total_inventory_units = (
    int(inventory_df["quantity"].sum())
    if not inventory_df.empty else 0
)

total_inventory_records = len(inventory_df)
total_requests = len(requests_df)

if not requests_df.empty:
    pending_requests = int(
        (requests_df["display_status"] == "Pending").sum()
    )

    partial_requests = int(
        (
            requests_df["display_status"] ==
            "Partially Allocated"
        ).sum()
    )

    denied_requests = int(
        (requests_df["display_status"] == "Denied").sum()
    )

    allocated_requests = int(
        (requests_df["display_status"] == "Allocated").sum()
    )

else:
    pending_requests = 0
    partial_requests = 0
    denied_requests = 0
    allocated_requests = 0

active_catalogue_items = (
    int((catalogue_df["is_active"] == 1).sum())
    if not catalogue_df.empty else 0
)

st.subheader("Operations Dashboard")

col1, col2, col3, col4, col5 = st.columns(5)

col1.metric(
    "Inventory Records",
    format_number(total_inventory_records)
)

col2.metric(
    "Total Stock Units",
    format_number(total_inventory_units)
)

col3.metric(
    "Community Requests",
    format_number(total_requests)
)

col4.metric(
    "Pending Requests",
    format_number(pending_requests)
)

col5.metric(
    "Allocated Requests",
    format_number(allocated_requests)
)

st.caption(
    f"Active catalogue items: {active_catalogue_items} | "
    f"Partially allocated: {partial_requests} | "
    f"Denied requests: {denied_requests}"
)

st.divider()


# =========================================================
# AI OPERATIONS ANALYST
# =========================================================

st.header("🤖 ResourceFlow AI Analyst")

st.write(
    """
    Ask questions about inventory, warehouses, community requests,
    shortages and resource allocations.

    The AI uses the current operational database to provide analysis
    and recommendations. It cannot approve or deny requests.
    """
)

if "ai_messages" not in st.session_state:
    st.session_state.ai_messages = []


with st.expander("Example questions", expanded=False):
    st.markdown(
        """
        - Which items have the lowest available stock?
        - How many community requests are still pending?
        - Which warehouse holds the most inventory?
        - Do we have enough rice to fulfil all pending requests?
        - Which resources should receive priority?
        - Summarise the current allocation situation.
        """
    )


chat_col1, chat_col2 = st.columns([5, 1])

with chat_col2:
    if st.button("Clear Chat", use_container_width=True):
        st.session_state.ai_messages = []
        st.rerun()


for message in st.session_state.ai_messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])


with st.form("ai_question_form", clear_on_submit=True):
    user_question = st.text_input(
        "Ask ResourceFlow AI",
        placeholder="e.g. Which warehouse has the most stock?"
    )

    submitted = st.form_submit_button(
        "Send",
        use_container_width=True
    )


if submitted:
    if not user_question.strip():
        st.warning("Please enter a question.")

    else:
        previous_messages = st.session_state.ai_messages.copy()

        st.session_state.ai_messages.append({
            "role": "user",
            "content": user_question
        })

        with st.spinner("Analysing operational data..."):
            try:
                response = ask_resourceflow_ai(
                    user_question,
                    previous_messages
                )

            except Exception as error:
                response = (
                    f"Unable to process your question: {error}"
                )

        st.session_state.ai_messages.append({
            "role": "assistant",
            "content": response
        })

        st.rerun()


st.caption(
    "AI recommendations are advisory. All resource allocation "
    "decisions remain under human control."
)

st.divider()


# =========================================================
# ITEM CATALOGUE MANAGEMENT
# =========================================================

st.header("📋 Item Catalogue Management")

st.write(
    """
    Manage the list of resources your organisation handles.

    Catalogue items can exist without any stock in a warehouse.
    Adding an item here does not change inventory quantities.
    """
)

catalogue_records = get_item_catalogue(include_inactive=True)
catalogue_df = rows_to_dataframe(catalogue_records)

if not catalogue_df.empty:
    active_items_count = int(
        (catalogue_df["is_active"] == 1).sum()
    )

    inactive_items_count = int(
        (catalogue_df["is_active"] == 0).sum()
    )

else:
    active_items_count = 0
    inactive_items_count = 0


cat_col1, cat_col2 = st.columns(2)

cat_col1.metric("Active Catalogue Items", active_items_count)
cat_col2.metric("Inactive Catalogue Items", inactive_items_count)


# ---------------------------------------------------------
# ADD NEW CATALOGUE ITEM
# ---------------------------------------------------------

with st.expander("➕ Add New Catalogue Item", expanded=False):
    with st.form("add_catalogue_form"):
        new_item_name = st.text_input(
            "Item Name",
            placeholder="e.g. Baby Food (400g)"
        )

        new_item_category = st.selectbox(
            "Category",
            [
                "Food",
                "Water",
                "Medical",
                "Household",
                "Shelter",
                "Clothing",
                "Other"
            ]
        )

        add_catalogue_submitted = st.form_submit_button(
            "Add Catalogue Item",
            use_container_width=True
        )

    if add_catalogue_submitted:
        if not new_item_name.strip():
            st.error("Please enter an item name.")

        else:
            try:
                add_catalogue_item(
                    new_item_name.strip(),
                    new_item_category
                )

                st.success(
                    f"{new_item_name} added to the catalogue."
                )
                st.rerun()

            except ValueError as error:
                st.error(str(error))

            except Exception as error:
                st.error(
                    f"Unable to add catalogue item: {error}"
                )


# ---------------------------------------------------------
# EDIT EXISTING CATALOGUE ITEM
# ---------------------------------------------------------

with st.expander("✏️ Edit Catalogue Item", expanded=False):
    catalogue_records = get_item_catalogue(
        include_inactive=True
    )

    editable_items = list(catalogue_records)

    if not editable_items:
        st.info("There are no catalogue items to edit.")

    else:
        item_options = {
            (
                f"{item['item_name']} ({item['category']}) "
                f"- ID {item['id']}"
            ): item["id"]
            for item in editable_items
        }

        selected_edit_label = st.selectbox(
            "Select an item to edit",
            list(item_options.keys()),
            key="edit_catalogue_selection"
        )

        selected_edit_id = item_options[selected_edit_label]

        selected_edit_item = next(
            item for item in editable_items
            if item["id"] == selected_edit_id
        )

        with st.form("edit_catalogue_form"):
            edited_item_name = st.text_input(
                "Item Name",
                value=selected_edit_item["item_name"]
            )

            category_options = [
                "Food",
                "Water",
                "Medical",
                "Household",
                "Shelter",
                "Clothing",
                "Other"
            ]

            current_category = selected_edit_item["category"]

            if current_category not in category_options:
                category_options.append(current_category)

            edited_category = st.selectbox(
                "Category",
                category_options,
                index=category_options.index(current_category)
            )

            edit_catalogue_submitted = st.form_submit_button(
                "Save Changes",
                use_container_width=True
            )

        if edit_catalogue_submitted:
            if not edited_item_name.strip():
                st.error("Item name cannot be empty.")

            else:
                try:
                    update_catalogue_item(
                        selected_edit_id,
                        edited_item_name.strip(),
                        edited_category
                    )

                    st.success(
                        "Catalogue item updated successfully."
                    )

                    st.info(
                        "Matching inventory and request records "
                        "have also been updated where applicable."
                    )

                    st.rerun()

                except ValueError as error:
                    st.error(str(error))

                except Exception as error:
                    st.error(
                        f"Unable to update item: {error}"
                    )


# ---------------------------------------------------------
# ACTIVATE OR DEACTIVATE CATALOGUE ITEM
# ---------------------------------------------------------

with st.expander(
    "🔄 Activate or Deactivate Catalogue Item",
    expanded=False
):
    catalogue_records = get_item_catalogue(
        include_inactive=True
    )

    if not catalogue_records:
        st.info("No catalogue items are available.")

    else:
        status_options = {
            (
                f"{item['item_name']} - "
                f"{'Active' if item['is_active'] == 1 else 'Inactive'} "
                f"(ID {item['id']})"
            ): item
            for item in catalogue_records
        }

        selected_status_label = st.selectbox(
            "Select catalogue item",
            list(status_options.keys()),
            key="status_catalogue_selection"
        )

        selected_status_item = status_options[
            selected_status_label
        ]

        current_active_status = (
            selected_status_item["is_active"] == 1
        )

        if current_active_status:
            st.write(
                "This item is active and can be used for "
                "new inventory entries and community requests."
            )

            if st.button(
                "Deactivate Item",
                key="deactivate_catalogue_item"
            ):
                try:
                    set_catalogue_item_active(
                        selected_status_item["id"],
                        False
                    )

                    st.success("Catalogue item deactivated.")
                    st.rerun()

                except Exception as error:
                    st.error(str(error))

        else:
            st.write(
                "This item is inactive and cannot be used for "
                "new inventory entries or community requests."
            )

            if st.button(
                "Reactivate Item",
                key="reactivate_catalogue_item"
            ):
                try:
                    set_catalogue_item_active(
                        selected_status_item["id"],
                        True
                    )

                    st.success("Catalogue item reactivated.")
                    st.rerun()

                except Exception as error:
                    st.error(str(error))


# ---------------------------------------------------------
# DISPLAY CATALOGUE
# ---------------------------------------------------------

st.subheader("Registered Catalogue Items")

catalogue_records = get_item_catalogue(
    include_inactive=True
)

catalogue_df = rows_to_dataframe(catalogue_records)

if not catalogue_df.empty:
    display_catalogue = catalogue_df[
        ["id", "item_name", "category", "is_active"]
    ].copy()

    display_catalogue["Status"] = (
        display_catalogue["is_active"]
        .map({1: "Active", 0: "Inactive"})
    )

    display_catalogue = display_catalogue.rename(
        columns={
            "id": "Item ID",
            "item_name": "Item Name",
            "category": "Category"
        }
    )

    display_catalogue = display_catalogue.drop(
        columns=["is_active"]
    )

    st.dataframe(
        display_catalogue,
        use_container_width=True,
        hide_index=True
    )

else:
    st.info("The item catalogue is empty.")


st.divider()


# =========================================================
# INVENTORY MANAGEMENT
# =========================================================

st.header("📦 Inventory Management")

st.write(
    """
    Add stock to existing catalogue items and assign the stock
    to a warehouse.
    """
)

catalogue_records = get_item_catalogue(
    include_inactive=False
)

active_catalogue = [
    item for item in catalogue_records
    if item["is_active"] == 1
]

if not active_catalogue:
    st.warning(
        "There are no active catalogue items. "
        "Add an item in Catalogue Management first."
    )

else:
    catalogue_lookup = {
        item["item_name"]: item
        for item in active_catalogue
    }

    inventory_col1, inventory_col2 = st.columns(2)

    with inventory_col1:
        with st.form("add_inventory_form"):
            selected_inventory_item = st.selectbox(
                "Select Item",
                list(catalogue_lookup.keys())
            )

            selected_inventory_category = catalogue_lookup[
                selected_inventory_item
            ]["category"]

            st.text_input(
                "Category",
                value=selected_inventory_category,
                disabled=True
            )

            inventory_quantity = st.number_input(
                "Quantity to Add",
                min_value=1,
                step=1
            )

            warehouse_name = st.selectbox(
                "Warehouse",
                [
                    "Lagos Warehouse",
                    "Abuja Warehouse",
                    "Kano Warehouse",
                    "Port Harcourt Warehouse",
                    "Maiduguri Warehouse"
                ]
            )

            inventory_submitted = st.form_submit_button(
                "Add Stock",
                use_container_width=True
            )

        if inventory_submitted:
            try:
                add_inventory(
                    selected_inventory_item,
                    selected_inventory_category,
                    int(inventory_quantity),
                    warehouse_name
                )

                st.success(
                    f"Added {inventory_quantity} units of "
                    f"{selected_inventory_item} to "
                    f"{warehouse_name}."
                )

                st.rerun()

            except ValueError as error:
                st.error(str(error))

            except Exception as error:
                st.error(
                    f"Unable to add inventory: {error}"
                )


# ---------------------------------------------------------
# CURRENT INVENTORY
# ---------------------------------------------------------

st.subheader("Current Inventory")

inventory_records = get_inventory()
inventory_df = rows_to_dataframe(inventory_records)

if not inventory_df.empty:
    inventory_display = inventory_df[
        [
            "id",
            "item_name",
            "category",
            "quantity",
            "warehouse"
        ]
    ].copy()

    inventory_display = inventory_display.rename(
        columns={
            "id": "Record ID",
            "item_name": "Item Name",
            "category": "Category",
            "quantity": "Quantity",
            "warehouse": "Warehouse"
        }
    )

    st.dataframe(
        inventory_display,
        use_container_width=True,
        hide_index=True
    )

else:
    st.info("No inventory records found.")


# ---------------------------------------------------------
# WAREHOUSE STOCK SUMMARY
# ---------------------------------------------------------

st.subheader("Warehouse Stock Summary")

if not inventory_df.empty:
    warehouse_summary = (
        inventory_df
        .groupby("warehouse")["quantity"]
        .sum()
        .reset_index()
        .sort_values(
            by="quantity",
            ascending=False
        )
    )

    warehouse_summary = warehouse_summary.rename(
        columns={
            "warehouse": "Warehouse",
            "quantity": "Total Stock Units"
        }
    )

    st.dataframe(
        warehouse_summary,
        use_container_width=True,
        hide_index=True
    )

else:
    st.info("Warehouse stock information is unavailable.")


st.divider()


# =========================================================
# COMMUNITY REQUEST MANAGEMENT
# =========================================================

st.header("📝 Community Request Management")

st.write(
    """
    Register resource requests from communities.

    Requests can be registered even when the requested item
    currently has no stock.
    """
)

catalogue_records = get_item_catalogue(
    include_inactive=False
)

active_catalogue = [
    item for item in catalogue_records
    if item["is_active"] == 1
]

if not active_catalogue:
    st.warning(
        "Add an active catalogue item before registering "
        "community requests."
    )

else:
    active_item_names = [
        item["item_name"]
        for item in active_catalogue
    ]

    with st.form("community_request_form"):
        community_name = st.text_input(
            "Community Name",
            placeholder="e.g. Gwagwalada Community"
        )

        requested_item = st.selectbox(
            "Requested Item",
            active_item_names
        )

        requested_quantity = st.number_input(
            "Quantity Needed",
            min_value=1,
            step=1
        )

        request_priority = st.selectbox(
            "Request Priority",
            ["High", "Medium", "Low"],
            index=1,
            help="High: immediate need. Medium: important need. Low: routine need."
        )

        request_submitted = st.form_submit_button(
            "Register Request",
            use_container_width=True
        )

    if request_submitted:
        if not community_name.strip():
            st.error("Please enter a community name.")

        else:
            try:
                add_request(
                    community_name.strip(),
                    requested_item,
                    int(requested_quantity),
                    request_priority
                )

                st.success(
                    f"Request registered for {community_name}."
                )

                st.rerun()

            except ValueError as error:
                st.error(str(error))

            except Exception as error:
                st.error(
                    f"Unable to register request: {error}"
                )


# ---------------------------------------------------------
# REGISTERED COMMUNITY REQUESTS
# ---------------------------------------------------------

st.subheader("Registered Community Requests")

request_records = get_requests()
requests_df = rows_to_dataframe(request_records)

if not requests_df.empty:
    request_display = requests_df[
        [
            "id",
            "community_name",
            "item_name",
            "quantity_needed",
            "allocated_quantity",
            "remaining_quantity",
            "display_status",
            "priority",
            "created_at"
        ]
    ].copy()

    request_display["Request Date"] = (
        request_display["created_at"].apply(format_timestamp)
    )

    request_display = request_display.drop(
        columns=["created_at"]
    )

    request_display = request_display.rename(
        columns={
            "id": "Request ID",
            "community_name": "Community",
            "item_name": "Requested Item",
            "quantity_needed": "Requested Quantity",
            "priority": "Priority",
            "allocated_quantity": "Allocated Quantity",
            "remaining_quantity": "Remaining Quantity",
            "display_status": "Status"
        }
    )

    st.dataframe(
        request_display,
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "Status is calculated from approved allocation records. "
        "A partially allocated request remains Pending in the "
        "database until its full quantity has been allocated."
    )

else:
    st.info("No community requests have been registered.")


st.divider()


# =========================================================
# RESOURCE AVAILABILITY ANALYSIS
# =========================================================

st.header("📊 Resource Availability Analysis")

st.write(
    """
    Compare each pending request against current inventory.

    Each request is assessed as an independent what-if scenario.
    Stock is not reserved for other pending requests during this analysis.
    """
)

analysis = get_request_analysis()

if not analysis.empty:
    analysis_display = analysis.copy()

    analysis_display = analysis_display.rename(
        columns={
            "request_id": "Request ID",
            "community_name": "Community",
            "item_name": "Requested Item",
            "priority": "Priority",
            "quantity_requested": "Requested Quantity",
            "already_allocated": "Already Allocated",
            "remaining_needed": "Remaining Demand",
            "available_stock": "Current Stock (Independent Scenario)",
            "recommended_allocation": "Possible Allocation If Approved Now",
            "shortage": "Potential Shortage If Approved Now",
            "recommendation": "Recommendation"
        }
    )

    st.dataframe(
        analysis_display,
        use_container_width=True,
        hide_index=True
    )

    pending_analysis = analysis[
        analysis["recommendation"].isin([
            "Sufficient stock available",
            "Partial allocation possible",
            "Insufficient stock"
        ])
    ]

    total_remaining_demand = int(
        pending_analysis["remaining_needed"].sum()
    )

    requests_with_shortage = int(
        (pending_analysis["shortage"] > 0).sum()
    )

    pending_analysis_count = len(pending_analysis)

    analysis_col1, analysis_col2, analysis_col3 = st.columns(3)

    analysis_col1.metric(
        "Remaining Pending Demand",
        format_number(total_remaining_demand)
    )

    analysis_col2.metric(
        "Pending Requests With Potential Shortage",
        format_number(requests_with_shortage)
    )

    analysis_col3.metric(
        "Pending Requests Assessed",
        format_number(pending_analysis_count)
    )

    st.caption(
        "Each pending request is compared with the same current stock "
        "snapshot. The possible allocations and shortages are independent "
        "what-if results; do not add them together as if stock were "
        "reserved for every request. When an allocation is approved, "
        "inventory is deducted and the analysis refreshes."
    )

else:
    st.info(
        "No resource availability analysis is available yet."
    )


st.divider()


# =========================================================
# ALLOCATION PLANNING AND APPROVAL CENTRE
# =========================================================

st.header("⚖️ Allocation Planning and Approval Centre")

st.write(
    """
    Review possible allocations and decide whether to approve
    or deny community requests.

    Allocation approval deducts stock from the relevant warehouse.
    Request priority helps operators review urgent needs first; it does
    not reserve stock or automatically approve a request.
    """
)

st.caption(
    "Each pending request is assessed independently against current "
    "stock. These are what-if scenarios, not simultaneous stock "
    "reservations. Approving one request updates the stock and refreshes "
    "the recommendations for the others."
)

allocation_plan = get_allocation_plan()

if allocation_plan:
    allocation_plan_df = pd.DataFrame(allocation_plan)

    priority_filter = st.selectbox(
        "Filter requests by priority",
        ["All", "High", "Medium", "Low"],
        index=0,
        key="allocation_priority_filter"
    )

    if priority_filter != "All":
        allocation_plan_df = allocation_plan_df[
            allocation_plan_df["priority"] == priority_filter
        ]

    allocation_display = allocation_plan_df[
        [
            "request_id",
            "community_name",
            "item_name",
            "priority",
            "quantity_requested",
            "already_allocated",
            "remaining_needed",
            "available_stock",
            "recommended_allocation",
            "shortage",
            "recommendation"
        ]
    ].copy()

    allocation_display = allocation_display.rename(
        columns={
            "request_id": "Request ID",
            "community_name": "Community",
            "item_name": "Requested Item",
            "priority": "Priority",
            "quantity_requested": "Quantity Requested",
            "already_allocated": "Already Allocated",
            "remaining_needed": "Remaining Demand",
            "available_stock": "Current Stock (Independent Scenario)",
            "recommended_allocation": "Possible Allocation If Approved Now",
            "shortage": "Potential Shortage If Approved Now",
            "recommendation": "Recommendation"
        }
    )

    if allocation_display.empty:
        st.info("No pending requests match this priority filter.")
    else:
        st.dataframe(
            allocation_display,
            use_container_width=True,
            hide_index=True
        )

    st.subheader("Review Pending Requests")

    pending_allocation_records = get_requests()

    pending_allocation_records = [
        record for record in pending_allocation_records
        if record["status"] == "Pending"
    ]

    priority_order = {"High": 0, "Medium": 1, "Low": 2}
    pending_allocation_records.sort(
        key=lambda record: (
            priority_order.get(record["priority"], 1),
            record["id"]
        )
    )

    if pending_allocation_records:
        request_options = {
            (
                f"Request #{record['id']} | "
                f"{record['community_name']} | "
                f"{record['item_name']} | "
                f"Priority: {record['priority']} | "
                f"Requested: {record['quantity_needed']} | "
                f"Allocated: {record['allocated_quantity']} | "
                f"Remaining: {record['remaining_quantity']}"
            ): record["id"]
            for record in pending_allocation_records
        }

        selected_request_label = st.selectbox(
            "Select a pending request",
            list(request_options.keys())
        )

        selected_request_id = request_options[
            selected_request_label
        ]

        approve_col, deny_col = st.columns(2)

        with approve_col:
            if st.button(
                "Approve Allocation",
                type="primary",
                use_container_width=True
            ):
                try:
                    result = approve_request(
                        selected_request_id
                    )

                    allocated_quantity = result.get(
                        "allocated", 0
                    )

                    remaining_quantity = result.get(
                        "remaining", 0
                    )

                    allocation_status = result.get(
                        "status", "Unknown"
                    )

                    st.success(
                        f"Allocation processed. "
                        f"Allocated: {allocated_quantity} units. "
                        f"Remaining: {remaining_quantity} units. "
                        f"Database status: {allocation_status}."
                    )

                    st.rerun()

                except ValueError as error:
                    st.error(str(error))

                except Exception as error:
                    st.error(
                        f"Unable to approve allocation: {error}"
                    )

        with deny_col:
            if st.button(
                "Deny Request",
                use_container_width=True
            ):
                try:
                    deny_request(selected_request_id)

                    st.warning(
                        f"Request #{selected_request_id} "
                        f"has been denied."
                    )

                    st.rerun()

                except ValueError as error:
                    st.error(str(error))

                except Exception as error:
                    st.error(
                        f"Unable to deny request: {error}"
                    )

    else:
        st.info("There are no pending requests to review.")

else:
    st.info(
        "No pending allocation recommendations are available."
    )


st.divider()


# =========================================================
# ALLOCATION HISTORY
# =========================================================

st.header("📑 Approved Allocation History")

st.write(
    """
    Review allocation records and track the quantities
    distributed to communities.
    """
)

allocation_records = get_allocations()
allocations_df = rows_to_dataframe(allocation_records)

if not allocations_df.empty:
    allocation_display = allocations_df.copy()

    allocation_display["Approval Date"] = (
        allocation_display["approved_at"].apply(
            format_timestamp
        )
    )

    expected_columns = [
        "allocation_id",
        "request_id",
        "community_name",
        "item_name",
        "quantity_allocated",
        "warehouse",
        "status",
        "Approval Date"
    ]

    allocation_display = allocation_display[
        expected_columns
    ]

    allocation_display = allocation_display.rename(
        columns={
            "allocation_id": "Allocation ID",
            "request_id": "Request ID",
            "community_name": "Community",
            "item_name": "Item",
            "quantity_allocated": "Quantity Allocated",
            "warehouse": "Warehouse",
            "status": "Status"
        }
    )

    st.dataframe(
        allocation_display,
        use_container_width=True,
        hide_index=True
    )

    approved_allocations = allocations_df[
        allocations_df["status"] == "Approved"
    ]

    total_allocated_units = int(
        approved_allocations[
            "quantity_allocated"
        ].sum()
    )

    st.metric(
        "Total Approved Allocation Units",
        format_number(total_allocated_units)
    )

else:
    st.info("No allocation history is available yet.")


st.divider()


# =========================================================
# ALLOCATION PERFORMANCE AND EXPORTABLE REPORTS
# =========================================================

st.header("📈 Allocation Performance and Reports")

st.write(
    "Filter operational records, review performance and export reports "
    "for management review."
)

report_request_records = get_requests()
report_requests_df = rows_to_dataframe(report_request_records)
report_allocation_records = get_allocations()
report_allocations_df = rows_to_dataframe(report_allocation_records)

if report_requests_df.empty:
    st.info("Reports will be available after community requests are registered.")
else:
    # Prepare numeric fields without changing the source DataFrame.
    report_requests_df = report_requests_df.copy()
    for column in [
        "quantity_needed", "allocated_quantity", "remaining_quantity"
    ]:
        report_requests_df[column] = pd.to_numeric(
            report_requests_df[column], errors="coerce"
        ).fillna(0)

    if "priority" not in report_requests_df.columns:
        report_requests_df["priority"] = "Not recorded"
    else:
        report_requests_df["priority"] = (
            report_requests_df["priority"].fillna("Not recorded")
        )

    # Parse request dates as UTC, then convert to the organisation's timezone.
    if "created_at" in report_requests_df.columns:
        parsed_dates = pd.to_datetime(
            report_requests_df["created_at"], errors="coerce", utc=True
        )
        report_requests_df["request_date"] = (
            parsed_dates.dt.tz_convert("Africa/Lagos").dt.date
        )
    else:
        report_requests_df["request_date"] = pd.NaT

    valid_dates = report_requests_df["request_date"].dropna()

    st.subheader("Report Filters")
    filter_col1, filter_col2 = st.columns(2)

    if not valid_dates.empty:
        default_start = min(valid_dates)
        default_end = max(valid_dates)
        with filter_col1:
            selected_date_range = st.date_input(
                "Request date range",
                value=(default_start, default_end),
                min_value=default_start,
                max_value=default_end,
                key="report_date_range"
            )
    else:
        selected_date_range = ()
        with filter_col1:
            st.caption("No valid request dates are recorded yet.")

    item_options = sorted(
        report_requests_df["item_name"].dropna().astype(str).unique().tolist()
    )
    community_options = sorted(
        report_requests_df["community_name"].dropna().astype(str).unique().tolist()
    )
    priority_order = ["High", "Medium", "Low", "Not recorded"]
    recorded_priorities = report_requests_df["priority"].astype(str).unique().tolist()
    priority_options = [p for p in priority_order if p in recorded_priorities]
    priority_options += sorted(
        p for p in recorded_priorities if p not in priority_order
    )

    with filter_col2:
        selected_priorities = st.multiselect(
            "Priority", priority_options, default=priority_options,
            key="report_priority_filter"
        )

    filter_col3, filter_col4 = st.columns(2)
    with filter_col3:
        selected_items = st.multiselect(
            "Items", item_options, default=item_options,
            key="report_item_filter"
        )
    with filter_col4:
        selected_communities = st.multiselect(
            "Communities", community_options, default=community_options,
            key="report_community_filter"
        )

    filtered_requests = report_requests_df.copy()

    if len(selected_date_range) == 2:
        date_start, date_end = selected_date_range
        filtered_requests = filtered_requests[
            filtered_requests["request_date"].notna()
            & filtered_requests["request_date"].between(date_start, date_end)
        ]

    filtered_requests = filtered_requests[
        filtered_requests["priority"].isin(selected_priorities)
        & filtered_requests["item_name"].astype(str).isin(selected_items)
        & filtered_requests["community_name"].astype(str).isin(selected_communities)
    ].copy()

    st.divider()
    st.subheader("Performance Summary")

    total_requested_units = int(filtered_requests["quantity_needed"].sum())
    total_approved_units = int(filtered_requests["allocated_quantity"].sum())
    active_mask = filtered_requests["display_status"].isin(
        ["Pending", "Partially Allocated"]
    ) if "display_status" in filtered_requests.columns else pd.Series(
        False, index=filtered_requests.index
    )
    outstanding_units = int(
        filtered_requests.loc[active_mask, "remaining_quantity"].sum()
    )
    fulfilment_rate = (
        total_approved_units / total_requested_units * 100
        if total_requested_units else 0
    )

    approval_times = pd.to_numeric(
        filtered_requests.get(
            "hours_to_first_approval", pd.Series(index=filtered_requests.index, dtype=float)
        ), errors="coerce"
    ).dropna()
    average_first_approval_hours = (
        float(approval_times.mean()) if not approval_times.empty else None
    )

    metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)
    metric_col1.metric("Requests", format_number(len(filtered_requests)))
    metric_col2.metric("Units Requested", format_number(total_requested_units))
    metric_col3.metric("Units Approved", format_number(total_approved_units))
    metric_col4.metric("Fulfilment Rate", f"{fulfilment_rate:.1f}%")

    extra_col1, extra_col2 = st.columns(2)
    extra_col1.metric("Outstanding Active Demand", format_number(outstanding_units))
    extra_col2.metric(
        "Average Time to First Approval",
        format_duration(average_first_approval_hours)
        if average_first_approval_hours is not None else "Not available"
    )

    st.caption(
        "Fulfilment rate is approved units divided by requested units in the "
        "filtered records. Outstanding demand includes Pending and Partially "
        "Allocated requests only. Denied requests remain in total submitted demand."
    )

    # Build reusable grouped summaries for the screen and exported files.
    summary_source = filtered_requests.copy()
    summary_source["outstanding_active_demand"] = summary_source[
        "remaining_quantity"
    ].where(active_mask, 0)

    def make_summary(group_column):
        summary = (
            summary_source.groupby(group_column, dropna=False)
            .agg(
                requests_count=("id", "count"),
                quantity_requested=("quantity_needed", "sum"),
                quantity_approved=("allocated_quantity", "sum"),
                outstanding_active_demand=("outstanding_active_demand", "sum")
            )
            .reset_index()
        )
        summary["fulfilment_rate_percent"] = (
            summary["quantity_approved"]
            .div(summary["quantity_requested"].replace(0, pd.NA))
            .fillna(0) * 100
        ).round(1)
        return summary

    item_summary = make_summary("item_name")
    community_summary = make_summary("community_name")
    priority_summary = make_summary("priority")

    priority_sort = {"High": 0, "Medium": 1, "Low": 2, "Not recorded": 3}
    priority_summary["_sort"] = priority_summary["priority"].map(
        priority_sort
    ).fillna(4)
    priority_summary = priority_summary.sort_values("_sort").drop(columns="_sort")

    st.subheader("Performance by Item")
    st.dataframe(
        item_summary.rename(columns={
            "item_name": "Item", "requests_count": "Requests",
            "quantity_requested": "Units Requested",
            "quantity_approved": "Units Approved",
            "outstanding_active_demand": "Outstanding Active Demand",
            "fulfilment_rate_percent": "Fulfilment Rate (%)"
        }), use_container_width=True, hide_index=True
    )

    if not item_summary.empty:
        st.bar_chart(item_summary.set_index("item_name")[[
            "quantity_requested", "quantity_approved"
        ]])

    st.subheader("Performance by Community")
    st.dataframe(
        community_summary.rename(columns={
            "community_name": "Community", "requests_count": "Requests",
            "quantity_requested": "Units Requested",
            "quantity_approved": "Units Approved",
            "outstanding_active_demand": "Outstanding Active Demand",
            "fulfilment_rate_percent": "Fulfilment Rate (%)"
        }), use_container_width=True, hide_index=True
    )

    if not community_summary.empty:
        st.bar_chart(community_summary.set_index("community_name")[[
            "quantity_requested", "quantity_approved"
        ]])

    st.subheader("Performance by Priority")
    st.dataframe(
        priority_summary.rename(columns={
            "priority": "Priority", "requests_count": "Requests",
            "quantity_requested": "Units Requested",
            "quantity_approved": "Units Approved",
            "outstanding_active_demand": "Outstanding Active Demand",
            "fulfilment_rate_percent": "Fulfilment Rate (%)"
        }), use_container_width=True, hide_index=True
    )

    # Filter allocation history to match the selected requests.
    if not report_allocations_df.empty:
        filtered_allocations = report_allocations_df[
            report_allocations_df["request_id"].isin(
                filtered_requests["id"].tolist()
            )
        ].copy()
    else:
        filtered_allocations = pd.DataFrame()

    # Prepare readable request records for exports.
    export_requests = filtered_requests.copy()
    export_requests["request_date"] = export_requests[
        "request_date"
    ].astype(str).replace("NaT", "Not recorded")

    request_export_columns = [
        column for column in [
            "id", "community_name", "item_name", "priority",
            "quantity_needed", "allocated_quantity", "remaining_quantity",
            "display_status", "request_date"
        ] if column in export_requests.columns
    ]
    export_requests = export_requests[request_export_columns].rename(columns={
        "id": "Request ID", "community_name": "Community",
        "item_name": "Item", "priority": "Priority",
        "quantity_needed": "Quantity Requested",
        "allocated_quantity": "Quantity Approved",
        "remaining_quantity": "Remaining Quantity",
        "display_status": "Status", "request_date": "Request Date"
    })

    st.divider()
    st.subheader("Export Operational Reports")
    st.write(
        "Exports use the filters selected above. Excel includes separate "
        "sheets for requests, item performance, community performance, "
        "priority performance and allocation history."
    )

    import io
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    )

    excel_buffer = io.BytesIO()
    with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
        export_requests.to_excel(writer, sheet_name="Requests", index=False)
        item_summary.to_excel(writer, sheet_name="By Item", index=False)
        community_summary.to_excel(writer, sheet_name="By Community", index=False)
        priority_summary.to_excel(writer, sheet_name="By Priority", index=False)
        if not filtered_allocations.empty:
            filtered_allocations.to_excel(
                writer, sheet_name="Allocation History", index=False
            )
        else:
            pd.DataFrame(columns=["No matching allocation records"]).to_excel(
                writer, sheet_name="Allocation History", index=False
            )

    csv_data = export_requests.to_csv(index=False).encode("utf-8-sig")

    pdf_buffer = io.BytesIO()
    pdf_doc = SimpleDocTemplate(
        pdf_buffer, pagesize=landscape(A4),
        rightMargin=12 * mm, leftMargin=12 * mm,
        topMargin=12 * mm, bottomMargin=12 * mm
    )
    styles = getSampleStyleSheet()
    story = [
        Paragraph("ResourceFlow AI - Operational Performance Report", styles["Title"]),
        Spacer(1, 5 * mm),
        Paragraph(
            f"Requests: {len(filtered_requests):,} | "
            f"Units requested: {total_requested_units:,} | "
            f"Units approved: {total_approved_units:,} | "
            f"Fulfilment rate: {fulfilment_rate:.1f}% | "
            f"Outstanding active demand: {outstanding_units:,}",
            styles["BodyText"]
        ),
        Spacer(1, 4 * mm),
        Paragraph(
            "The fulfilment rate uses all filtered submitted demand, including "
            "denied requests. Outstanding demand includes Pending and "
            "Partially Allocated requests only.", styles["BodyText"]
        ),
        Spacer(1, 6 * mm)
    ]

    def add_pdf_table(title, dataframe, headers):
        story.append(Paragraph(title, styles["Heading2"]))
        if dataframe.empty:
            story.append(Paragraph("No records for this section.", styles["BodyText"]))
            story.append(Spacer(1, 4 * mm))
            return
        table_data = [headers]
        for _, row in dataframe.iterrows():
            table_data.append([str(row.get(col, "")) for col in headers])
        table = Table(table_data, repeatRows=1, hAlign="LEFT")
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#263B53")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.35, colors.grey),
            ("FONTSIZE", (0, 0), (-1, -1), 7),
            ("PADDING", (0, 0), (-1, -1), 4),
            ("VALIGN", (0, 0), (-1, -1), "TOP")
        ]))
        story.append(table)
        story.append(Spacer(1, 5 * mm))

    add_pdf_table(
        "Performance by Item", item_summary,
        ["item_name", "requests_count", "quantity_requested",
         "quantity_approved", "outstanding_active_demand", "fulfilment_rate_percent"]
    )
    add_pdf_table(
        "Performance by Community", community_summary,
        ["community_name", "requests_count", "quantity_requested",
         "quantity_approved", "outstanding_active_demand", "fulfilment_rate_percent"]
    )
    add_pdf_table(
        "Performance by Priority", priority_summary,
        ["priority", "requests_count", "quantity_requested",
         "quantity_approved", "outstanding_active_demand", "fulfilment_rate_percent"]
    )
    pdf_doc.build(story)

    download_col1, download_col2, download_col3 = st.columns(3)
    with download_col1:
        st.download_button(
            "Download Excel Report", data=excel_buffer.getvalue(),
            file_name="resourceflow_operational_report.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )
    with download_col2:
        st.download_button(
            "Download Requests CSV", data=csv_data,
            file_name="resourceflow_community_requests.csv",
            mime="text/csv", use_container_width=True
        )
    with download_col3:
        st.download_button(
            "Download PDF Summary", data=pdf_buffer.getvalue(),
            file_name="resourceflow_operational_summary.pdf",
            mime="application/pdf", use_container_width=True
        )

# =========================================================
# FOOTER
# =========================================================

st.divider()

st.caption(
    """
    ResourceFlow AI | Humanitarian Resource Management System

    Built with Python, Streamlit, SQLite, Pandas and OpenAI.

    AI provides operational insights. Human reviewers retain
    control over allocation and approval decisions.
    """
)
