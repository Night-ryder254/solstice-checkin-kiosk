import redis
from src.config.settings import settings

r = redis.Redis(
    host=settings.redis_host,
    port=settings.redis_port,
    password=settings.redis_password,
    decode_responses=True,
)

STREAM = "prototype_stream"
GROUP = "prototype_group"
CONSUMER = "prototype_consumer_1"

# Create the consumer group (mkstream=True creates the stream if it doesn't exist yet)
try:
    r.xgroup_create(STREAM, GROUP, id="0", mkstream=True)
    print(f"Created group '{GROUP}' on stream '{STREAM}'")
except redis.exceptions.ResponseError as e:
    if "BUSYGROUP" in str(e):
        print(f"Group '{GROUP}' already exists — continuing")
    else:
        raise

# Publish a message
msg_id = r.xadd(STREAM, {"attendee_id": "A123", "action": "print_badge"})
print(f"Published message: {msg_id}")

# Consume it
response = r.xreadgroup(GROUP, CONSUMER, {STREAM: ">"}, count=1, block=2000)
print("Read response:", response)

if response:
    stream_name, messages = response[0]
    for message_id, fields in messages:
        print(f"Processing message {message_id}: {fields}")
        r.xack(STREAM, GROUP, message_id)
        print(f"Acked message {message_id}")