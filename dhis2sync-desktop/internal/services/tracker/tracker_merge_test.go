package tracker

import "testing"

func TestMergeAttributesPrefersSourceValue(t *testing.T) {
	dest := []TrackerAttribute{
		{Attribute: "attrA", Value: "old"},
		{Attribute: "attrB", Value: "keep"},
	}
	source := []TrackerAttribute{
		{Attribute: "attrA", Value: "new"},
		{Attribute: "attrC", Value: "added"},
		{Attribute: "attrB", Value: ""},
	}

	merged := mergeAttributes(source, dest)
	byAttr := map[string]string{}
	for _, attr := range merged {
		byAttr[attr.Attribute] = attr.Value
	}

	if byAttr["attrA"] != "new" {
		t.Fatalf("expected attrA to be overwritten, got %q", byAttr["attrA"])
	}
	if byAttr["attrB"] != "keep" {
		t.Fatalf("expected attrB to be preserved, got %q", byAttr["attrB"])
	}
	if byAttr["attrC"] != "added" {
		t.Fatalf("expected attrC to be added, got %q", byAttr["attrC"])
	}
}

func TestMergeDataValuesPreservesDestWhenSourceMissing(t *testing.T) {
	dest := []DataValue{
		{DataElement: "deA", Value: "old"},
	}
	source := []DataValue{
		{DataElement: "deA", Value: "new"},
		{DataElement: "deB", Value: ""},
	}

	merged := mergeDataValues(source, dest)
	byDe := map[string]string{}
	for _, dv := range merged {
		byDe[dv.DataElement] = dv.Value
	}

	if byDe["deA"] != "new" {
		t.Fatalf("expected deA to be overwritten, got %q", byDe["deA"])
	}
	if byDe["deB"] != "" {
		t.Fatalf("expected deB to remain empty, got %q", byDe["deB"])
	}
}

func TestMergeEventsMatchesByUID(t *testing.T) {
	dest := []TrackerEvent{
		{Event: "evtA", Status: "COMPLETED"},
	}
	source := []TrackerEvent{
		{Event: "evtA", Status: "ACTIVE"},
		{Event: "evtB", Status: "ACTIVE"},
	}

	merged := mergeEvents(source, dest)
	byID := map[string]string{}
	for _, evt := range merged {
		byID[evt.Event] = evt.Status
	}

	if byID["evtA"] != "COMPLETED" {
		t.Fatalf("expected dest status to be preserved, got %q", byID["evtA"])
	}
	if byID["evtB"] != "ACTIVE" {
		t.Fatalf("expected evtB to be added, got %q", byID["evtB"])
	}
}
