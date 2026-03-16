
Task
Revamp processes large volumes of user behavior events from e-commerce platforms to better understand customer behavior and power personalized marketing. For this exercise, you’ll build a simple event processing service. You can use any language or framework you’re comfortable with.

1. Event API
Implement an endpoint: POST /events to receive user events.

Example request body:

{
  "event_id": "evt_001",
  "user_id": "u123",
  "event_type": "product_view",
  "product_id": "p45"
}
Supported event types are: product_view, add_to_cart, and purchase.

Events should be persisted to storage.

2. User Summary API
Implement an endpoint: GET /users/{user_id}/summary that returns a summary of the user’s behavior.

Example response:

{
  "user_id": "u123",
  "views": 5,
  "adds_to_cart": 2,
  "purchases": 1
}
3. Duplicate Events
In real systems, the same event may be sent more than once because of retries. Your system should ensure that events with the same event_id are not counted more than once.

4. README
Please include a short README covering:

your data model / storage design

how you would scale the system to handle high event volume if needed (no need to implement this)

any assumptions or tradeoffs you made

Submission
Please upload the code to a GitHub repository and send us the link.
