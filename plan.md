# simple event processing service



## POST /events to receive user events
## done
{
  "event_id": "evt_001",
  "user_id": "u123",
  "event_type": "product_view",
  "product_id": "p45"
}

Event types are: product_view, add_to_cart, and purchase

Events should be persisted to storage.
done via sqlite / postgres w/ connectors
## GET /users/{user_id}/summary that returns a summary of the user’s behavior ##Done

{
  "user_id": "u123",
  "views": 5,
  "adds_to_cart": 2,
  "purchases": 1
}

## Duplicate events: events with same event_id are not counted more than once
Fix with is duplicate in sql 
### done

## Readme: -TODO
short
your data model / storage design
how you would scale the system to handle high event volume if needed - this will be fun
any assumptions or tradeoffs you made

ToDo:
have to propose a scalable way + 