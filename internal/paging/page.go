package paging

import (
	"errors"
	"math"
)

const (
	DefaultSize = 20
	MaxSize     = 100
)

var ErrInvalid = errors.New("invalid pagination")

type Request struct {
	Number int64
	Size   int64
}

func (p Request) Validate() error {
	if p.Number < 1 || p.Size < 1 || p.Size > MaxSize || p.Number-1 > math.MaxInt64/p.Size {
		return ErrInvalid
	}
	return nil
}

func (p Request) Offset() int64 {
	return (p.Number - 1) * p.Size
}

type Metadata struct {
	TotalItems int64 `json:"total_items"`
	TotalPages int64 `json:"total_pages"`
	HasPrev    bool  `json:"has_prev"`
	HasNext    bool  `json:"has_next"`
}

func (p Request) Metadata(total int64) Metadata {
	pages := total / p.Size
	if total%p.Size != 0 {
		pages++
	}
	return Metadata{
		TotalItems: total, TotalPages: pages,
		HasPrev: p.Number > 1, HasNext: p.Number < pages,
	}
}
